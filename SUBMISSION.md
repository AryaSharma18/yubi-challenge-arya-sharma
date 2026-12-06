# Problem 1 - High-Precision Bond Pricing Engine
**Candidate Name:** Arya Sharma
**Institution & Roll Identifier:** VIT Bhopal University | <ROLL NUMBER> 23BAI10869
**GitHub Repository Link:** <URL>
**Target Commit Hash:** <SHA>

## 1. Problem Definition
Price fixed-income instruments deterministically from term-sheet conventions (day count, schedule,
business-day rules), invert price to yield, report risk, and run at high throughput.

## 2. Solution Approach with use case
1. User supplies a JSON term sheet and settlement date.
2. Engine validates it (clear errors on bad input), builds the coupon schedule, prices from yield,
   or solves yield from a quoted clean price, then reports duration, convexity and DV01.
3. Trade-off: float math in the hot path, Decimal only at the output boundary. This keeps batch
   pricing fast while giving fixed, reproducible rounding (6 dp, banker's).

## 3. User Interface Design
CLI: `python -m bondengine.cli price <termsheet.json> <settle> <yield>` and `demo`.

## 4. System Architecture & Technical Approach
Dirty price = sum CF_k / (1 + y/f)^(w+k), with w = 1 - accrued fraction of the current period.
Accrued fraction = DC(prev, settle) / DC(prev, next) using the term sheet's convention.
Yield solver: Newton inside a bisection bracket (never leaves the bracket, so it always converges).
Batch: NumPy broadcast over a padded (bonds x periods) matrix.
Elasticity: log-log OLS, e = d lnQ / d lnP, with a 95% CI. (Interpretation of the vague phrase "price elasticity of demand": demand for an issue as a function of offered price.)

## 5. Invariants, Concurrency & Edge Conditions
Invariants (property-tested with hypothesis, all 5 conventions, 4 frequencies): price strictly decreasing
in yield; yield(price(y)) = y within 1e-5; par bond at coupon date prices at 100; zero-coupon equals
discounted face; dirty = clean + accrued; analytic duration/convexity/DV01 match finite differences.
Edges: end-of-month clamping, leap years, holiday/weekend payment dates, settlement on a coupon date,
zero/negative yields, very short maturity, invalid term sheets. Pure functions: no shared state.

## 6. Empirical Benchmarks & Performance Metrics
FILL IN from `make run` output on your machine: bonds/second for 1,000,000 random bonds, plus CPU/RAM.
(Reference run in a cloud sandbox: ~1.26M bonds/s.) Random uniform coupons 2-10%, yields 2-12%, 2-40 coupons left.

## 7. Trade-Off Analysis & Scalability Limits
Float vs Decimal (speed vs exactness at the boundary). Padded matrix wastes memory for mixed maturities
(memory O(N x max periods)). At 10x: sort by tenor and chunk, or multiprocess / move the kernel to Rust/Numba.
Limitation: first-period stubs are treated as regular.

## 8. AI Assistance Audit Log
Tools: Claude. <ADD ONE REAL BUG YOU FIND AND FIX - see notes>
