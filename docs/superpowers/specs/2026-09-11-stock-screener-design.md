# Stock Screener Design

## Overview

Autonomous stock discovery module that finds growth stocks via screener filters, feeds each through the full TradingAgents pipeline, and writes qualifying tickers (confidence score 7+) to a text file. No human input required — discovery feeds analysis feeds output.

## Stock Discovery

**Module:** `tradingagents/screener/discovery.py`

**Function:** `discover_growth_stocks(screener_config: dict) -> list[str]`

Uses `yfinance` to find US-listed growth stocks matching:

| Filter | Default |
|--------|---------|
| Min market cap | $1B |
| Revenue growth YoY | > 10% |
| Min avg daily volume | 500K |
| Exchange | NYSE, NASDAQ |
| Max candidates | 20 |

All defaults configurable via `screener_config` dict:

```python
screener_config = {
    "min_market_cap": 1_000_000_000,
    "min_revenue_growth": 0.10,
    "min_avg_volume": 500_000,
    "max_candidates": 20,
}
```

`max_candidates` caps how many tickers enter the full LLM pipeline per run (cost control).

## Pipeline Integration

**Module:** `tradingagents/screener/runner.py`

**Function:** `screen_stocks(config: dict, screener_config: dict) -> list[ScreenResult]`

Flow:

1. `discover_growth_stocks(screener_config)` → list of tickers
2. For each ticker:
   - Instantiate `TradingAgentsGraph(config=config)`
   - Feed ticker: `ta.propagate(ticker, today_date)`
   - Extract rating via existing `extract_rating()`
   - Map rating to numeric score
   - If score >= 7 → append to results
3. Write qualifying results to output file

**Rating → Score mapping:**

| Rating | Score |
|--------|-------|
| Buy | 9 |
| Overweight | 7 |
| Hold | 5 |
| Underweight | 3 |
| Sell | 1 |

Threshold of 7 means only Buy and Overweight stocks make the output file.

**Error handling:** If a ticker errors out (bad data, LLM failure), log warning, skip, continue to next ticker.

**ScreenResult dataclass:**

```python
@dataclass
class ScreenResult:
    ticker: str
    score: int      # 1, 3, 5, 7, or 9
    rating: str     # Buy, Overweight, Hold, Underweight, Sell
```

## Output

**File:** `screened_stocks.txt` (configurable via `screener_config["output_path"]`)

**Format:**

```
# Screened: 2026-09-11
NVDA | 9 | Buy
MSFT | 7 | Overweight
```

One qualifying stock per line. Timestamp header. File overwritten each run.

## CLI

New Typer subcommand registered in `cli/main.py`:

```bash
tradingagents screen                      # run with defaults
tradingagents screen --max-candidates 10  # limit pipeline runs
tradingagents screen --min-score 8        # only Buy-rated stocks
tradingagents screen --output picks.txt   # custom output path
```

## Module Structure

```
tradingagents/screener/
├── __init__.py
├── discovery.py      # discover_growth_stocks()
└── runner.py          # screen_stocks(), ScreenResult, output writer
```

CLI wiring: new `screen` command in `cli/main.py`.

## Dependencies

- `yfinance` — already installed
- `TradingAgentsGraph` — existing, no modifications
- `extract_rating()` from `tradingagents.agents.utils.rating` — existing

No new external dependencies required.
