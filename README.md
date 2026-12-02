# A02 · One-day VaR and Expected Shortfall

**Desk decision:** compare two transparent ways to calculate daily tail risk and flag historical exceptions. The constant dollar DV01 vector of +320/+540/−280 at 2/5/10 years is fictional. Real U.S. Treasury published yields generate modelled mark-to-market losses, not returns on a traded portfolio.

- `python run.py` produces `backtest.csv`, `results.json` and offline `index.html` from the provided frozen source. `python run.py --refresh` downloads the official archive; `--source PATH` can replay a local provider file. Source: U.S. Department of the Treasury.
- Once at least 500 prior market changes exist, independently compute the historical 99% loss threshold (order-statistic quantile) and mean upper 1% tail (fractional boundary weighting). Compare with a normal mean/stdev model. Start scoring 2020; final 2024 estimate is historical, not current. Each rolling cut excludes the scored observation.
- Results include observed breach count, Kupiec unconditional coverage and pinball/quantile loss. Tail dependence may make asymptotic statistics unreliable; no claim of ES backtest validation, regulatory capital suitability, execution prices or investment performance.
- Positive DV01 denotes USD loss from rising yield. Treasury changes are in basis points. No convexity, carry, liquidity, spread or close-time effects.
- Run checks with `python -m unittest -v`.

Optional interaction tests: `node check_dashboard.mjs` checks embedded JavaScript locally; `python browser_test.py` also checks desktop and mobile rendering after installing Playwright and Chromium.
