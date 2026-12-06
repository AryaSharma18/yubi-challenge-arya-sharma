"""Cash-flow schedule generation.

Coupon dates are generated BACKWARD from maturity (standard convention) using
month arithmetic with end-of-month clamping. Unadjusted dates drive accrual and
yield maths; adjusted dates (business-day rule) are the actual payment dates.
"""
from datetime import date, timedelta
from calendar import monthrange
from .termsheet import TermSheet

def add_months(d: date, months: int, anchor_day: int) -> date:
    """Add months, using anchor_day clamped to the month length (keeps 31st -> 30th/28th)."""
    total = d.year * 12 + (d.month - 1) + months
    y, m = divmod(total, 12)
    return date(y, m + 1, min(anchor_day, monthrange(y, m + 1)[1]))

def is_business_day(d: date, holidays) -> bool:
    return d.weekday() < 5 and d not in holidays

def adjust(d: date, rule: str, holidays) -> date:
    if rule == "none" or is_business_day(d, holidays):
        return d
    if rule == "preceding":
        step = -1
    else:
        step = 1
    x = d
    while not is_business_day(x, holidays):
        x += timedelta(days=step)
    if rule == "modified_following" and x.month != d.month:
        x = d
        while not is_business_day(x, holidays):
            x -= timedelta(days=1)
    return x

def coupon_dates(ts: TermSheet) -> list:
    """Unadjusted coupon dates, ascending, from first coupon after issue to maturity."""
    step = 12 // ts.frequency
    anchor = ts.maturity.day
    dates, k = [ts.maturity], 1
    while True:
        d = add_months(ts.maturity, -step * k, anchor)
        if d <= ts.issue:
            break
        dates.append(d)
        k += 1
    return sorted(dates)

def payment_schedule(ts: TermSheet) -> list:
    """List of (unadjusted_date, adjusted_pay_date)."""
    return [(d, adjust(d, ts.business_day, ts.holidays)) for d in coupon_dates(ts)]

def surrounding_coupons(ts: TermSheet, settle: date):
    """Return (prev_coupon, next_coupon, index_of_next, remaining_dates) for a settlement date."""
    step = 12 // ts.frequency
    dates = coupon_dates(ts)
    if settle >= ts.maturity:
        raise ValueError("settlement must be before maturity")
    if settle < ts.issue:
        raise ValueError("settlement before issue date")
    # the notional period start before first coupon
    boundaries = [add_months(dates[0], -step, ts.maturity.day)] + dates
    # NOTE: a first-period stub (issue off-cycle) is treated as a regular period from the
    # notional start; documented simplification.
    for i in range(1, len(boundaries)):
        if boundaries[i - 1] <= settle < boundaries[i]:
            return boundaries[i - 1], boundaries[i], i - 1, dates[i - 1:]
    raise ValueError("settlement date not inside any coupon period")
