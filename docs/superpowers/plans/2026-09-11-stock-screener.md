# Stock Screener Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an autonomous stock screener that discovers growth stocks, runs each through the full TradingAgents pipeline, and writes qualifying tickers (score 7+) to a text file.

**Architecture:** New `tradingagents/screener/` module with two files: `discovery.py` for stock discovery via yfinance screener filters, and `runner.py` for orchestrating the pipeline loop and writing output. A new `screen` CLI command in `cli/main.py` wires it all together.

**Tech Stack:** yfinance (existing dependency), TradingAgentsGraph (existing), Typer (existing CLI framework)

---

### Task 1: Create screener package with discovery module

**Files:**
- Create: `tradingagents/screener/__init__.py`
- Create: `tradingagents/screener/discovery.py`
- Create: `tests/test_screener_discovery.py`

- [ ] **Step 1: Write the failing test for discover_growth_stocks**

```python
# tests/test_screener_discovery.py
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
    with patch("tradingagents.screener.discovery._fetch_candidates") as mock_fetch:
        mock_fetch.return_value = ["AAPL", "NVDA", "MSFT"]
        result = discover_growth_stocks()
        assert isinstance(result, list)
        assert len(result) <= DEFAULT_SCREENER_CONFIG["max_candidates"]


def test_discover_growth_stocks_respects_max_candidates():
    with patch("tradingagents.screener.discovery._fetch_candidates") as mock_fetch:
        mock_fetch.return_value = [f"TICK{i}" for i in range(50)]
        config = {**DEFAULT_SCREENER_CONFIG, "max_candidates": 5}
        result = discover_growth_stocks(config)
        assert len(result) <= 5


def test_discover_growth_stocks_returns_empty_on_failure():
    with patch("tradingagents.screener.discovery._fetch_candidates") as mock_fetch:
        mock_fetch.side_effect = Exception("API error")
        result = discover_growth_stocks()
        assert result == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_discovery.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tradingagents.screener'`

- [ ] **Step 3: Create the screener package init**

```python
# tradingagents/screener/__init__.py
"""Autonomous stock screener module."""
```

- [ ] **Step 4: Write the discovery module**

```python
# tradingagents/screener/discovery.py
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
    """Fetch candidate tickers from yfinance using growth filters.

    Uses yfinance's Screener to find US-listed stocks matching the
    configured market cap, revenue growth, and volume thresholds.
    """
    min_market_cap = config["min_market_cap"]
    min_avg_volume = config["min_avg_volume"]

    # yfinance screen using predefined screener for large-cap gainers,
    # then filter further with our criteria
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
        # Fallback: use a predefined sector scan via yf.Sector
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
    """Discover growth stocks matching screener filters.

    Args:
        config: Screener configuration. Uses DEFAULT_SCREENER_CONFIG if None.

    Returns:
        List of ticker symbols, capped at max_candidates.
    """
    cfg = {**DEFAULT_SCREENER_CONFIG, **(config or {})}
    max_candidates = cfg["max_candidates"]

    try:
        candidates = _fetch_candidates(cfg)
        if not candidates:
            logger.warning("No candidates found from screener")
            return []

        # Filter by revenue growth
        filtered = _filter_by_growth(candidates, cfg)
        logger.info(
            "Screener: %d candidates -> %d after growth filter",
            len(candidates), len(filtered),
        )
        return filtered[:max_candidates]
    except Exception:
        logger.exception("Stock discovery failed")
        return []
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_discovery.py -v`
Expected: All 4 tests PASS

- [ ] **Step 6: Commit**

```bash
git add tradingagents/screener/__init__.py tradingagents/screener/discovery.py tests/test_screener_discovery.py
git commit -m "feat(screener): add stock discovery module with growth filters"
```

---

### Task 2: Create the runner module with ScreenResult and pipeline loop

**Files:**
- Create: `tradingagents/screener/runner.py`
- Create: `tests/test_screener_runner.py`

- [ ] **Step 1: Write the failing test for ScreenResult and score mapping**

```python
# tests/test_screener_runner.py
"""Tests for the stock screener runner module."""

from unittest.mock import MagicMock, patch

import pytest

from tradingagents.screener.runner import (
    RATING_TO_SCORE,
    ScreenResult,
    _write_results,
    screen_stocks,
)


def test_rating_to_score_mapping():
    assert RATING_TO_SCORE["Buy"] == 9
    assert RATING_TO_SCORE["Overweight"] == 7
    assert RATING_TO_SCORE["Hold"] == 5
    assert RATING_TO_SCORE["Underweight"] == 3
    assert RATING_TO_SCORE["Sell"] == 1


def test_screen_result_dataclass():
    result = ScreenResult(ticker="NVDA", score=9, rating="Buy")
    assert result.ticker == "NVDA"
    assert result.score == 9
    assert result.rating == "Buy"


def test_write_results_creates_file(tmp_path):
    output_file = tmp_path / "screened.txt"
    results = [
        ScreenResult(ticker="NVDA", score=9, rating="Buy"),
        ScreenResult(ticker="MSFT", score=7, rating="Overweight"),
    ]
    _write_results(results, str(output_file))
    content = output_file.read_text()
    assert "NVDA | 9 | Buy" in content
    assert "MSFT | 7 | Overweight" in content
    assert "# Screened:" in content


def test_write_results_empty_list(tmp_path):
    output_file = tmp_path / "screened.txt"
    _write_results([], str(output_file))
    content = output_file.read_text()
    assert "# Screened:" in content
    # No ticker lines
    lines = [l for l in content.strip().splitlines() if not l.startswith("#")]
    assert len(lines) == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_runner.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tradingagents.screener.runner'`

- [ ] **Step 3: Write the runner module**

```python
# tradingagents/screener/runner.py
"""Run discovered stocks through the TradingAgents pipeline and output results."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

from tradingagents.agents.utils.rating import extract_rating
from tradingagents.default_config import DEFAULT_CONFIG
from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.screener.discovery import DEFAULT_SCREENER_CONFIG, discover_growth_stocks

logger = logging.getLogger(__name__)

RATING_TO_SCORE: dict[str, int] = {
    "Buy": 9,
    "Overweight": 7,
    "Hold": 5,
    "Underweight": 3,
    "Sell": 1,
}


@dataclass
class ScreenResult:
    """Result of screening a single stock through the pipeline."""
    ticker: str
    score: int
    rating: str


def _write_results(results: list[ScreenResult], output_path: str) -> None:
    """Write qualifying results to the output file.

    Format:
        # Screened: 2026-09-11
        NVDA | 9 | Buy
        MSFT | 7 | Overweight
    """
    today = datetime.now().strftime("%Y-%m-%d")
    lines = [f"# Screened: {today}"]
    for r in results:
        lines.append(f"{r.ticker} | {r.score} | {r.rating}")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    logger.info("Wrote %d result(s) to %s", len(results), output_path)


def screen_stocks(
    config: dict | None = None,
    screener_config: dict | None = None,
) -> list[ScreenResult]:
    """Discover growth stocks and run each through the full TradingAgents pipeline.

    Args:
        config: TradingAgents config dict. Uses DEFAULT_CONFIG if None.
        screener_config: Screener-specific config. Uses DEFAULT_SCREENER_CONFIG if None.

    Returns:
        List of ScreenResult for stocks scoring at or above min_score.
    """
    cfg = config or DEFAULT_CONFIG.copy()
    scfg = {**DEFAULT_SCREENER_CONFIG, **(screener_config or {})}
    min_score = scfg["min_score"]
    output_path = scfg["output_path"]

    # Step 1: Discover tickers
    logger.info("Discovering growth stocks...")
    tickers = discover_growth_stocks(scfg)
    if not tickers:
        logger.warning("No tickers discovered. Nothing to screen.")
        _write_results([], output_path)
        return []

    logger.info("Discovered %d ticker(s): %s", len(tickers), ", ".join(tickers))

    # Step 2: Run each through the pipeline
    today = datetime.now().strftime("%Y-%m-%d")
    results: list[ScreenResult] = []
    qualifying: list[ScreenResult] = []

    for i, ticker in enumerate(tickers, 1):
        logger.info("[%d/%d] Analyzing %s...", i, len(tickers), ticker)
        try:
            ta = TradingAgentsGraph(config=cfg)
            _, decision = ta.propagate(ticker, today)

            rating = extract_rating(decision)
            if rating is None:
                logger.warning("  %s: no parseable rating, skipping", ticker)
                continue

            score = RATING_TO_SCORE.get(rating, 5)
            result = ScreenResult(ticker=ticker, score=score, rating=rating)
            results.append(result)

            if score >= min_score:
                qualifying.append(result)
                logger.info("  %s: %s (score %d) ✓ QUALIFIES", ticker, rating, score)
            else:
                logger.info("  %s: %s (score %d) — below threshold", ticker, rating, score)

        except Exception:
            logger.exception("  %s: pipeline failed, skipping", ticker)
            continue

    # Step 3: Write qualifying results
    _write_results(qualifying, output_path)

    logger.info(
        "Screening complete: %d analyzed, %d qualifying (score >= %d)",
        len(results), len(qualifying), min_score,
    )
    return qualifying
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_runner.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add tradingagents/screener/runner.py tests/test_screener_runner.py
git commit -m "feat(screener): add pipeline runner with score mapping and file output"
```

---

### Task 3: Add the `screen` CLI command

**Files:**
- Modify: `cli/main.py` (add new `screen` command at end of file, before `if __name__`)
- Create: `tests/test_screener_cli.py`

- [ ] **Step 1: Write the failing test for the CLI command**

```python
# tests/test_screener_cli.py
"""Tests for the screener CLI command."""

from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from cli.main import app

runner = CliRunner()


def test_screen_command_exists():
    """The 'screen' command should be registered on the Typer app."""
    result = runner.invoke(app, ["screen", "--help"])
    assert result.exit_code == 0
    assert "screen" in result.output.lower() or "Screen" in result.output


def test_screen_command_passes_max_candidates():
    with patch("cli.main.screen_stocks") as mock_screen:
        mock_screen.return_value = []
        result = runner.invoke(app, ["screen", "--max-candidates", "5"])
        assert result.exit_code == 0
        call_args = mock_screen.call_args
        screener_cfg = call_args[1].get("screener_config") or call_args[0][1]
        assert screener_cfg["max_candidates"] == 5
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_cli.py -v`
Expected: FAIL — `screen` command not registered

- [ ] **Step 3: Add the screen command to cli/main.py**

Add these imports near the top of `cli/main.py` (after the existing `from tradingagents...` imports around line 44):

```python
from tradingagents.screener.runner import screen_stocks
```

Add this command before the `if __name__ == "__main__":` block (before line 1337):

```python
@app.command()
def screen(
    max_candidates: int = typer.Option(
        20,
        "--max-candidates",
        help="Maximum number of stocks to run through the pipeline.",
    ),
    min_score: int = typer.Option(
        7,
        "--min-score",
        help="Minimum score threshold (7 = Overweight+, 9 = Buy only).",
    ),
    output: str = typer.Option(
        "screened_stocks.txt",
        "--output",
        help="Output file path for qualifying stocks.",
    ),
):
    """Discover growth stocks and screen them through the full TradingAgents pipeline."""
    config = DEFAULT_CONFIG.copy()
    screener_config = {
        "max_candidates": max_candidates,
        "min_score": min_score,
        "output_path": output,
    }

    console.print("[bold cyan]TradingAgents Stock Screener[/bold cyan]")
    console.print(f"Max candidates: {max_candidates}")
    console.print(f"Min score: {min_score}")
    console.print(f"Output: {output}")
    console.print()

    results = screen_stocks(config=config, screener_config=screener_config)

    if results:
        console.print(f"\n[bold green]Found {len(results)} qualifying stock(s):[/bold green]")
        for r in results:
            console.print(f"  {r.ticker} | {r.score} | {r.rating}")
        console.print(f"\nResults written to: [bold]{output}[/bold]")
    else:
        console.print("\n[yellow]No stocks met the threshold.[/yellow]")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_cli.py -v`
Expected: All 2 tests PASS

- [ ] **Step 5: Run the full test suite to check for regressions**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/ -v --timeout=30`
Expected: All existing tests still pass

- [ ] **Step 6: Commit**

```bash
git add cli/main.py tests/test_screener_cli.py
git commit -m "feat(screener): add 'screen' CLI command for autonomous stock screening"
```

---

### Task 4: Update screener package exports and add integration smoke test

**Files:**
- Modify: `tradingagents/screener/__init__.py`
- Create: `tests/test_screener_integration.py`

- [ ] **Step 1: Update the package __init__ with public exports**

```python
# tradingagents/screener/__init__.py
"""Autonomous stock screener module."""

from tradingagents.screener.discovery import DEFAULT_SCREENER_CONFIG, discover_growth_stocks
from tradingagents.screener.runner import RATING_TO_SCORE, ScreenResult, screen_stocks

__all__ = [
    "DEFAULT_SCREENER_CONFIG",
    "RATING_TO_SCORE",
    "ScreenResult",
    "discover_growth_stocks",
    "screen_stocks",
]
```

- [ ] **Step 2: Write an integration smoke test**

```python
# tests/test_screener_integration.py
"""Integration smoke test for the screener module imports and wiring."""

def test_screener_public_api_importable():
    from tradingagents.screener import (
        DEFAULT_SCREENER_CONFIG,
        RATING_TO_SCORE,
        ScreenResult,
        discover_growth_stocks,
        screen_stocks,
    )
    assert callable(discover_growth_stocks)
    assert callable(screen_stocks)
    assert isinstance(RATING_TO_SCORE, dict)
    assert isinstance(DEFAULT_SCREENER_CONFIG, dict)


def test_screen_result_from_package():
    from tradingagents.screener import ScreenResult
    r = ScreenResult(ticker="AAPL", score=9, rating="Buy")
    assert r.ticker == "AAPL"
```

- [ ] **Step 3: Run the integration test**

Run: `cd /Users/abdul/Documents/trading_bot/TradingAgents && python -m pytest tests/test_screener_integration.py -v`
Expected: All 2 tests PASS

- [ ] **Step 4: Commit**

```bash
git add tradingagents/screener/__init__.py tests/test_screener_integration.py
git commit -m "feat(screener): export public API and add integration smoke test"
```
