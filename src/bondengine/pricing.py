"""Pricing from yield (street convention), accrued interest, yield solving, risk."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN
from .daycount import year_fraction
from .schedule import surrounding_coupons
from .termsheet import TermSheet

PRICE_QUANTUM = Decimal("0.000001")   # prices quoted per 100 face, 6 dp, banker's rounding

def q(x: float) -> Decimal:
    return Decimal(repr(x)).quantize(PRICE_QUANTUM, rounding=ROUND_HALF_EVEN)

@dataclass(frozen=True)
class Cashflows:
    times: list        # periods from settlement (w, w+1, ...), in coupon periods
    amounts: list      # per 100 face
    accrued: float     # per 100 face
    freq: int

def cashflows(ts: TermSheet, settle: date) -> Cashflows:
    prev, nxt, _, remaining = surrounding_coupons(ts, settle)
    accrual_frac = year_fraction(prev, settle, ts.day_count) / year_fraction(prev, nxt, ts.day_count)
    coupon = float(ts.coupon_rate) * 100 / ts.frequency
    n = len(remaining)
    amounts = [coupon] * n
    amounts[-1] += 100.0
    times = [(1 - accrual_frac) + k for k in range(n)]
    return Cashflows(times, amounts, coupon * accrual_frac, ts.frequency)

def dirty_from_yield(cf: Cashflows, y: float) -> float:
    base = 1 + y / cf.freq
    if base <= 0:
        raise ValueError("yield too negative: 1 + y/f must be positive")
    return sum(a / base ** t for a, t in zip(cf.amounts, cf.times))

def price_from_yield(ts: TermSheet, settle: date, y: float) -> dict:
    cf = cashflows(ts, settle)
    dirty = dirty_from_yield(cf, y)
    return {"dirty": q(dirty), "accrued": q(cf.accrued), "clean": q(dirty - cf.accrued)}

def yield_from_price(ts: TermSheet, settle: date, clean: float, tol: float = 1e-12) -> float:
    """Safeguarded Newton: Newton steps kept inside a bracket that is shrunk by bisection."""
    cf = cashflows(ts, settle)
    target = clean + cf.accrued
    f = lambda y: dirty_from_yield(cf, y) - target
    lo, hi = -0.99 * cf.freq, 10.0
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise ValueError("price outside the range reachable by any yield in [-99%, 1000%]")
    y = 0.05
    for _ in range(200):
        fy = f(y)
        if abs(fy) < tol:
            return y
        if fy > 0:       # price too high -> need higher yield
            lo = y
        else:
            hi = y
        h = 1e-7
        d = (f(y + h) - f(y - h)) / (2 * h)
        step = y - fy / d if d != 0 else None
        y = step if step is not None and lo < step < hi else (lo + hi) / 2
    return y

def risk(ts: TermSheet, settle: date, y: float) -> dict:
    cf = cashflows(ts, settle)
    p = dirty_from_yield(cf, y)
    base = 1 + y / cf.freq
    pv = [a / base ** t for a, t in zip(cf.amounts, cf.times)]
    mac = sum(t * v for t, v in zip(cf.times, pv)) / p / cf.freq
    mod = mac / base
    conv = sum(v * t * (t + 1) for t, v in zip(cf.times, pv)) / (p * base ** 2 * cf.freq ** 2)
    return {"macaulay": mac, "modified": mod, "convexity": conv, "dv01": mod * p * 1e-4}
