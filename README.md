# Bond Pricing Engine (Yubi Challenge, Problem 1)

Deterministic bond pricing from a JSON term sheet: schedule generation, street-convention
pricing, yield solving, risk measures, vectorised batch pricing, and a price-elasticity estimator.

## One-command run (builds and runs demo in well under 3 minutes)
    make run          # docker build + docker run on the sample term sheet
    make local        # same demo without Docker
    make web          # dashboard at http://localhost:8000 (PowerShell: $env:PYTHONPATH="src"; python -m bondengine.web)
    make test         # 30 unit, edge-case and property-based tests

## Layout
    src/bondengine/  daycount.py  termsheet.py  schedule.py  pricing.py  batch.py  demand.py  cli.py  api.py  web.py  static/index.html
    tests/           test_core.py
    data/            sample_termsheet.json

## Flow
term sheet JSON -> validate -> coupon dates (backward from maturity) -> cash flows
-> price(yield) / yield(price) -> duration, convexity, DV01 -> batch benchmark.

## Conventions
Prices quoted per 100 face, rounded to 6 dp (banker's rounding, Decimal output).
Day counts: 30/360 US, 30E/360, ACT/360, ACT/365, ACT/ACT ISDA.
Business-day rules: none, following, modified following, preceding, with holiday lists.
Known simplification: an off-cycle first-coupon stub is treated as a regular period.
