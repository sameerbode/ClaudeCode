# Rules & Goals

## Project Goals
1. Research how to best use the Moxie indicator for trading stocks and futures
2. Develop best strategies for different timeframes (intraday and swing)
3. Identify missing angles/pieces that would make the strategy more potent
4. Use autoresearch methodology to systematically test and improve strategies
5. Make money both intraday and swing trading

## Rules
1. **Save all prompts** in `prompts.md`
2. **Save important rules and goals** in this file (`rules.md`)
3. **Do NOT look into other projects or folders** — stay within `moxie-research/`
4. **Do NOT override strategies** — append new strategies, never delete old ones
5. **Maintain a results file** (`results.md`) — record results with a summary of what was done to get them
6. **Use autoresearch framework** — leverage https://github.com/karpathy/autoresearch methodology for systematic experimentation
7. **Cover multiple timeframes** — intraday (1m, 5m, 15m, 1H) and swing (4H, Daily, Weekly)
8. **Cover multiple instruments** — stocks and futures
9. **Intraday: Cash session ONLY** — 8:30 AM to 3:00 PM CST. No pre-market, no post-market. Backtesting proved cash session has 82.9% WR vs 76.5% pre-market and 74.2% post-market. Avg PnL +0.118% cash vs +0.075% pre-market. This is a CORE rule for all intraday strategies.
10. **All intraday times in CST** — convert UTC to CST (UTC - 6) for all trade analysis and display
11. **Use clear, readable names** — no version numbers like v1/v2/v4 or codes like S3-A/S3-D. File names, strategy names, and indicator names must describe what they are (e.g. "moxie-confirmed-with-preview" not "moxie-indicator-v4")

## Autoresearch Approach (Adapted for Trading)
The autoresearch project by Karpathy is an autonomous AI research loop:
- Agent modifies a setup → runs an experiment → evaluates results → keeps/discards → repeats
- We adapt this: define indicator strategy → research/backtest → evaluate → refine → repeat
- Key metric: win rate, risk/reward ratio, profit factor, max drawdown
- Each iteration is logged in `results.md` with full context
