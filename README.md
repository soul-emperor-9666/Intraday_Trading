# Intraday Trading
Backtesting bot for various intraday trading algorithms using yfinance hourly candles. Focuses on only Nifty 50 stocks.

## Status

- Execution: backtesting only (no live orders, no broker API keys)
- Data Source: Yahoo Finance NSE 1 hour candles via yfinance — free and no API key required
- Strategy: Moving Average Crossover

## Safety rules baked into this project
- No live order placement code exists yet, backtest only.
- A cap on how much capital goes into one position
- If equity falls below a certain fixed parameter (equity_stop) then the bot sells everything and stops buying new stocks.

## Features
- Config-driven setup: Keeping dates, intervals, portfolio limits, fee inputs, and strategy windows in (`config/settings.json`) makes experimenting easy without editing source code.
- Wrote a fixed-width file formatter with f.seek() byte-offset binary search.

## Steps taken to simulate real world data
- Awareness of survivorship bias and corporate actions: Accounting for ticker demergers, mergers, and index swaps (rather than just using today's constituent list blindly)
- Evaluating signals on the prior candle's Close and executing on the next candle's Open avoids basic signal lookahead
- Realistic Indian market friction: Modeling brokerage caps, STT, NSE exchange charges, SEBI turnover fees, stamp duty, GST, and slippage

## File Layout

```text
Intraday_Trading-main/
  .github/
    workflows/
      run_pipeline.yml      GitHub Actions workflow to automate the pipeline
  config/
    settings.json           backtest, risk, strategy, and friction parameters
    Tickers.csv             generated list of Nifty 50 ticker symbols
  data/
    raw/                    raw OHLCV hourly data via yfinance 
    processed/              cleaned and standardized candle CSVs 
  python/
    functions.py            data fetching, cleaning, friction, metrics & plotting
    strategies/
      ma_crossover.py       MA crossover trading logic & position management
  results/
    ma_crossover.csv        daily equity curve, friction, and net PnL log
    ma_crossover.png        3-panel plot (Capital, Net PnL & Friction)
    trades_ma_crossover.csv granular per-trade audit log
  .gitignore                files and folders excluded from Git
  LICENSE                   repository license
  main_pipeline.py          main orchestrator script
  README.md                 project documentation
  requirements.txt          Python package dependencies
```
## How to Use this project

- Use the file (`config/settings.json`) to adjust the parameters.
- yfinance only provides hourly candles for past 730 days so make sure not to exceed it.
- **Run on GitHub:** Trigger the GitHub Workflow (`.github/workflows/run_pipeline.yml`).
- **Run locally:**
  ```bash
  pip install -r requirements.txt
  python main_pipeline.py
  ```
- Results are stored in (`results/ma_crossover.png`) as a graph and (`results/ma_crossover.csv`) as a CSV file.
- Use (`results/trades_ma_crossover.csv`) to view each individual trade.

## Configuration

| Section | Variable | Value | Description |
| :--- | :--- | :--- | :--- |
| `data` | `start_date` | `"2025-12-31"` | Start date for downloading historical data and running the backtest |
| `data` | `end_date` | `"2026-12-31"` | End date for downloading historical data and running the backtest |
| `data` | `interval` | `"1h"` | Candlestick timeframe fetched from `yfinance` |
| `portfolio` | `initial_capital` | `100000` | Starting portfolio capital (in INR) |
| `portfolio` | `capital_risk_pct_per_trade` | `0.05` | Percentage of capital risked per trade for position sizing |
| `portfolio` | `max_open_positions` | `1` | Maximum number of concurrent open positions allowed |
| `portfolio` | `equity_stop` | `85000` | Minimum portfolio value threshold below which new buy orders stop |
| `strategy` | `square_off_time` | `"15:15"` | Mandatory intraday exit time for all open positions |
| `friction` | `brokerage_per_order` | `20` | Flat maximum brokerage fee per order (in INR) |
| `friction` | `brokerage_pct` | `0.03` | Percentage-based brokerage fee per order |
| `friction` | `stt` | `0.025` | Securities Transaction Tax percentage applied on sell value |
| `friction` | `nse_exchange_transaction_charges` | `0.00297` | NSE exchange transaction fee percentage on total turnover |
| `friction` | `sebi_turnover_charges` | `0.0001` | SEBI turnover fee percentage on total turnover |
| `friction` | `stamp_duty` | `0.003` | Stamp duty percentage applied on buy value |
| `friction` | `gst` | `18` | Goods and Services Tax percentage applied on brokerage, NSE, and SEBI charges |
| `friction` | `slippage_pct` | `0.05` | Estimated slippage percentage added to buys and deducted from sells |
| `ma_crossover` | `long_window` | `7` | Number of candles used for the long-term moving average |
| `ma_crossover` | `short_window` | `3` | Number of candles used for the short-term moving average |
| `ma_crossover` | `score_ceiling` | `10.0` | Upper bound for crossover strength score to filter out overextended entries |
| `ma_crossover` | `score_floor` | `1.0` | Lower bound for crossover strength score required to trigger a buy signal |

## Performance

![Backtest Results](results/ma_crossover.png)

| Metric | Value |
| :--- | :--- |
| **Total Return** | `-4.08%` |
| **CAGR** | `-4.08%` |
| **Win Rate** | `41.42%` |
| **Average Win** | `128.10` |
| **Average Loss** | `119.50` |
| **Payoff Ratio** | `1.07` |
| **Profit Factor** | `0.76` |
| **Expectancy per Trade** | `-16.94` |
| **Friction Drag %** | `27.89%` |

---

"More strategies will be added to this project soon."
> *Disclaimer: For educational and backtesting purposes only — not financial advice.*
