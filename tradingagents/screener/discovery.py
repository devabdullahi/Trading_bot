"""Discover growth stocks using yfinance screener filters."""

from __future__ import annotations

import logging

import yfinance as yf

logger = logging.getLogger(__name__)

DEFAULT_SCREENER_CONFIG: dict = {
    "min_market_cap": 1_000_000_000,      # $1B
    "min_revenue_growth": 0.10,            # 10% YoY
    "min_avg_volume": 500_000,             # 500K daily
    "max_candidates": 20,
    "output_path": "screened_stocks.txt",
    "min_score": 7,
}


def _fetch_candidates(config: dict) -> list[str]:
    """Fetch candidate tickers from yfinance using growth filters."""
    min_market_cap = config["min_market_cap"]
    min_avg_volume = config["min_avg_volume"]

    try:
        screener = yf.Screener()
        screener.set_default_body({
            "offset": 0,
            "size": 100,
            "sortField": "intradaymarketcap",
            "sortType": "DESC",
            "quoteType": "EQUITY",
            "query": {
                "operator": "AND",
                "operands": [
                    {"operator": "or", "operands": [
                        {"operator": "EQ", "operand": ["exchange", "NMS"]},
                        {"operator": "EQ", "operand": ["exchange", "NYQ"]},
                    ]},
                    {"operator": "GT", "operand": ["intradaymarketcap", min_market_cap]},
                    {"operator": "GT", "operand": ["avgdailyvol3m", min_avg_volume]},
                ],
            },
        })
        response = screener.response
        quotes = response.get("quotes", [])
        tickers = [q["symbol"] for q in quotes if "symbol" in q]
        return tickers
    except Exception:
        logger.warning("Screener API failed, falling back to top tech tickers")
        try:
            tech = yf.Sector("technology")
            top = tech.top_companies
            if top is not None and not top.empty:
                return top.index.tolist()
        except Exception:
            logger.warning("Sector fallback also failed")
        return []


def _filter_by_growth(tickers: list[str], config: dict) -> list[str]:
    """Filter tickers by revenue growth threshold."""
    min_growth = config["min_revenue_growth"]
    passed = []
    for ticker in tickers:
        try:
            info = yf.Ticker(ticker).info
            revenue_growth = info.get("revenueGrowth")
            if revenue_growth is not None and revenue_growth >= min_growth:
                passed.append(ticker)
        except Exception:
            logger.debug("Skipping %s: failed to fetch info", ticker)
            continue
    return passed


def discover_growth_stocks(config: dict | None = None) -> list[str]:
    """Discover growth stocks matching screener filters."""
    cfg = {**DEFAULT_SCREENER_CONFIG, **(config or {})}
    max_candidates = cfg["max_candidates"]

    try:
        candidates = _fetch_candidates(cfg)
        if not candidates:
            logger.warning("No candidates found from screener")
            return []

        filtered = _filter_by_growth(candidates, cfg)
        logger.info(
            "Screener: %d candidates -> %d after growth filter",
            len(candidates), len(filtered),
        )
        return filtered[:max_candidates]
    except Exception:
        logger.exception("Stock discovery failed")
        return []
