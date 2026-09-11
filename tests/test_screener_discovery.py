"""Tests for the stock screener discovery module."""

from unittest.mock import MagicMock, patch

import pytest

from tradingagents.screener.discovery import discover_growth_stocks, DEFAULT_SCREENER_CONFIG


def test_default_screener_config_has_required_keys():
    assert "min_market_cap" in DEFAULT_SCREENER_CONFIG
    assert "min_revenue_growth" in DEFAULT_SCREENER_CONFIG
    assert "min_avg_volume" in DEFAULT_SCREENER_CONFIG
    assert "max_candidates" in DEFAULT_SCREENER_CONFIG


def test_discover_growth_stocks_returns_list():
    with patch("tradingagents.screener.discovery._fetch_candidates") as mock_fetch, \
         patch("tradingagents.screener.discovery._filter_by_growth") as mock_filter:
        mock_fetch.return_value = ["AAPL", "NVDA", "MSFT"]
        mock_filter.return_value = ["AAPL", "NVDA", "MSFT"]
        result = discover_growth_stocks()
        assert isinstance(result, list)
        assert len(result) <= DEFAULT_SCREENER_CONFIG["max_candidates"]


def test_discover_growth_stocks_respects_max_candidates():
    with patch("tradingagents.screener.discovery._fetch_candidates") as mock_fetch, \
         patch("tradingagents.screener.discovery._filter_by_growth") as mock_filter:
        tickers = [f"TICK{i}" for i in range(50)]
        mock_fetch.return_value = tickers
        mock_filter.return_value = tickers
        config = {**DEFAULT_SCREENER_CONFIG, "max_candidates": 5}
        result = discover_growth_stocks(config)
        assert len(result) <= 5


def test_discover_growth_stocks_returns_empty_on_failure():
    with patch("tradingagents.screener.discovery._fetch_candidates") as mock_fetch:
        mock_fetch.side_effect = Exception("API error")
        result = discover_growth_stocks()
        assert result == []
