"""Day-count conventions. Each function returns a day count or a year fraction."""
from datetime import date

def is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)

def days_30_360_us(d1: date, d2: date) -> int:
    """30/360 US (Bond Basis)."""
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day
    if dd1 == 31:
        dd1 = 30
    if dd2 == 31 and dd1 == 30:
        dd2 = 30
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

def days_30e_360(d1: date, d2: date) -> int:
    """30E/360 (Eurobond basis)."""
    dd1 = min(d1.day, 30)
    dd2 = min(d2.day, 30)
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)

def act_act_isda(d1: date, d2: date) -> float:
    """ACT/ACT ISDA: each calendar year's days divided by that year's length."""
    if d2 < d1:
        return -act_act_isda(d2, d1)
    if d1.year == d2.year:
        return (d2 - d1).days / (366 if is_leap(d1.year) else 365)
    end_y1 = date(d1.year + 1, 1, 1)
    start_y2 = date(d2.year, 1, 1)
    f1 = (end_y1 - d1).days / (366 if is_leap(d1.year) else 365)
    f2 = (d2 - start_y2).days / (366 if is_leap(d2.year) else 365)
    return f1 + (d2.year - d1.year - 1) + f2

CONVENTIONS = ("30/360", "30E/360", "ACT/360", "ACT/365", "ACT/ACT")

def year_fraction(d1: date, d2: date, convention: str) -> float:
    if convention == "30/360":
        return days_30_360_us(d1, d2) / 360
    if convention == "30E/360":
        return days_30e_360(d1, d2) / 360
    if convention == "ACT/360":
        return (d2 - d1).days / 360
    if convention == "ACT/365":
        return (d2 - d1).days / 365
    if convention == "ACT/ACT":
        return act_act_isda(d1, d2)
    raise ValueError(f"Unknown day-count convention: {convention!r}; use one of {CONVENTIONS}")
