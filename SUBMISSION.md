# Problem 1 - High-Precision Bond Pricing Engine
**Candidate Name:** Arya Sharma
**Institution & Roll Identifier:** VIT Bhopal University | 23BAI10869
**GitHub Repository Link:** https://github.com/AryaSharma18/yubi-challenge-arya-sharma
**Target Commit Hash:** 74e28cd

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
A web dashboard (python -m bondengine.web, then open localhost:8000) lets the user enter a term sheet and choose price-from-yield or yield-from-price. It shows clean and dirty price, accrued interest, duration, convexity, DV01, a price–yield curve and the cash-flow schedule. It is a thin UI over the tested engine, calling it through one JSON endpoint. A CLI is also provided.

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
HP Victus 15, AMD Ryzen 5 5600H, 8 GB RAM, Windows 11. Run in Docker (Python 3.12.3, NumPy 2.5.4): 1,000,000 random bonds (coupons 2–10%, yields 2–12%, 2–40 coupons left) priced in one vectorised call at about 310,300 bonds/s; about 438,000 bonds/s on native Python 3.13. This measures the pricing kernel only, not schedule generation

## 7. Trade-Off Analysis & Scalability Limits
Float vs Decimal (speed vs exactness at the boundary). Padded matrix wastes memory for mixed maturities
(memory O(N x max periods)). At 10x: sort by tenor and chunk, or multiprocess / move the kernel to Rust/Numba.
Limitation: first-period stubs are treated as regular.

## 8. AI Assistance Audit Log
Tools: Claude (coding assistance and review). I ran, tested, debugged, and verified the implementation locally.

Flaw 1: During testing, I identified that clicking Calculate with unchanged inputs provided no feedback, while an empty date field caused an “Invalid array length” error. I traced the issue and implemented input validation with clear feedback messages.

Flaw 2: I identified a circular dependency in the suggested commit SHA documentation approach. This was resolved by separating the code commit from the documentation-only commit.

Known limitation: First-coupon stub periods are currently treated as regular periods.
