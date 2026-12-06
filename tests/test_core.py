from datetime import date
from decimal import Decimal
import pytest
from hypothesis import given, settings, strategies as st
import numpy as np
from bondengine import daycount, schedule, pricing, termsheet, batch, demand

def mk(coupon=0.06, freq=2, issue=date(2020, 1, 15), mat=date(2030, 1, 15), dc="30/360", bd="following", hol=()):
    return termsheet.from_dict({"face": 1000, "coupon_rate": coupon, "frequency": freq,
        "issue": issue.isoformat(), "maturity": mat.isoformat(), "day_count": dc,
        "business_day": bd, "holidays": [h.isoformat() for h in hol]})

# ---- day count (known reference values) ----
def test_30_360_us_end_of_month():
    assert daycount.days_30_360_us(date(2024, 1, 31), date(2024, 3, 31)) == 60
def test_30e_360():
    assert daycount.days_30e_360(date(2024, 1, 30), date(2024, 3, 31)) == 60
def test_act_act_isda_known():
    # 2003-11-01 -> 2004-05-01 = 61/365 + 121/366 (ISDA definition example)
    assert daycount.act_act_isda(date(2003, 11, 1), date(2004, 5, 1)) == pytest.approx(61/365 + 121/366)
def test_leap_year_act365():
    assert daycount.year_fraction(date(2024, 2, 28), date(2024, 3, 1), "ACT/365") == pytest.approx(2/365)
def test_unknown_convention():
    with pytest.raises(ValueError):
        daycount.year_fraction(date(2024, 1, 1), date(2024, 2, 1), "BAD")

# ---- schedule ----
def test_schedule_count_and_end_of_month():
    ts = mk(freq=2, issue=date(2020, 8, 31), mat=date(2025, 8, 31))
    ds = schedule.coupon_dates(ts)
    assert len(ds) == 10 and ds[-1] == date(2025, 8, 31)
    assert date(2025, 2, 28) in ds            # clamped, not dropped
def test_business_day_following_and_modified():
    sat = date(2024, 8, 31)                   # Saturday
    assert schedule.adjust(sat, "following", ()) == date(2024, 9, 2)
    assert schedule.adjust(sat, "modified_following", ()) == date(2024, 8, 30)
    assert schedule.adjust(sat, "preceding", ()) == date(2024, 8, 30)
def test_holiday_pushes_payment():
    ts = mk(hol=[date(2027, 1, 15)], mat=date(2030, 1, 15))   # 2027-01-15 is a Friday
    pay = dict(schedule.payment_schedule(ts))
    assert pay[date(2027, 1, 15)] == date(2027, 1, 18)
def test_settle_on_coupon_date_is_in_new_period():
    ts = mk()
    prev, nxt, _, _ = schedule.surrounding_coupons(ts, date(2025, 1, 15))
    assert prev == date(2025, 1, 15)

# ---- term sheet validation ----
@pytest.mark.parametrize("bad", [{"face": -1}, {"frequency": 3}, {"day_count": "XX"}, {"coupon_rate": -0.01}])
def test_bad_termsheet(bad):
    d = {"face": 1000, "coupon_rate": 0.05, "frequency": 2, "issue": "2020-01-01", "maturity": "2030-01-01"}
    d.update(bad)
    with pytest.raises(ValueError):
        termsheet.from_dict(d)
def test_missing_field():
    with pytest.raises(ValueError, match="missing"):
        termsheet.from_dict({"face": 1})

# ---- pricing invariants ----
def test_par_bond_on_coupon_date():
    ts = mk(coupon=0.06)
    p = pricing.price_from_yield(ts, date(2025, 1, 15), 0.06)
    assert p["clean"] == Decimal("100.000000") and p["accrued"] == Decimal("0.000000")
def test_zero_coupon_is_discounted_face():
    ts = mk(coupon=0.0, freq=2, issue=date(2020, 1, 15), mat=date(2030, 1, 15))
    p = pricing.price_from_yield(ts, date(2025, 1, 15), 0.04)
    assert float(p["clean"]) == pytest.approx(100 / (1.02) ** 10, abs=1e-6)
def test_dirty_equals_clean_plus_accrued():
    p = pricing.price_from_yield(mk(), date(2025, 4, 3), 0.055)
    assert p["dirty"] - p["clean"] == p["accrued"] or abs(p["dirty"] - p["clean"] - p["accrued"]) <= Decimal("0.000001")
def test_settlement_validation():
    with pytest.raises(ValueError):
        pricing.price_from_yield(mk(), date(2031, 1, 1), 0.05)
def test_too_negative_yield():
    with pytest.raises(ValueError):
        pricing.price_from_yield(mk(), date(2025, 4, 3), -2.5)
def test_negative_and_zero_yield_work():
    ts = mk()
    assert pricing.price_from_yield(ts, date(2025, 4, 3), 0.0)["dirty"] > 100
    assert pricing.price_from_yield(ts, date(2025, 4, 3), -0.01)["dirty"] > pricing.price_from_yield(ts, date(2025, 4, 3), 0.0)["dirty"]
def test_short_maturity():
    ts = mk(issue=date(2025, 1, 15), mat=date(2025, 7, 15))
    p = pricing.price_from_yield(ts, date(2025, 7, 14), 0.06)
    assert 100 < float(p["dirty"]) < 104

dcs = st.sampled_from(daycount.CONVENTIONS)
@settings(max_examples=150, deadline=None)
@given(y1=st.floats(-0.02, 0.2), dy=st.floats(0.0005, 0.05), dc=dcs, freq=st.sampled_from([1, 2, 4, 12]),
       coupon=st.floats(0.0, 0.12), off=st.integers(0, 700))
def test_price_decreasing_in_yield(y1, dy, dc, freq, coupon, off):
    ts = mk(coupon=coupon, freq=freq, dc=dc)
    s = date(2020, 1, 15).fromordinal(date(2020, 1, 16).toordinal() + off)
    a = pricing.price_from_yield(ts, s, y1)["dirty"]; b = pricing.price_from_yield(ts, s, y1 + dy)["dirty"]
    assert a > b

@settings(max_examples=100, deadline=None)
@given(y=st.floats(-0.01, 0.25), dc=dcs, freq=st.sampled_from([1, 2, 4, 12]), coupon=st.floats(0.0, 0.12),
       off=st.integers(0, 3000))
def test_yield_round_trip(y, dc, freq, coupon, off):
    ts = mk(coupon=coupon, freq=freq, dc=dc)
    s = date.fromordinal(date(2020, 1, 16).toordinal() + off)
    clean = pricing.price_from_yield(ts, s, y)["clean"]
    y2 = pricing.yield_from_price(ts, s, float(clean))
    # 6dp price rounding limits recoverable precision
    assert abs(y2 - y) < 1e-5

def test_risk_matches_finite_difference():
    ts, s, y = mk(), date(2025, 4, 3), 0.06
    cf = pricing.cashflows(ts, s); h = 1e-5
    p0 = pricing.dirty_from_yield(cf, y)
    up, dn = pricing.dirty_from_yield(cf, y + h), pricing.dirty_from_yield(cf, y - h)
    r = pricing.risk(ts, s, y)
    assert r["modified"] == pytest.approx(-(up - dn) / (2 * h) / p0, rel=1e-6)
    assert r["convexity"] == pytest.approx((up + dn - 2 * p0) / h**2 / p0, rel=1e-3)
    assert r["dv01"] == pytest.approx(-(up - dn) / (2 * h) * 1e-4, rel=1e-6)

# ---- batch parity with scalar ----
def test_batch_matches_scalar():
    ts = mk(coupon=0.06, freq=2)
    s = date(2025, 4, 3)
    cf = pricing.cashflows(ts, s)
    n = len(cf.times); w = cf.times[0]
    out = batch.dirty_batch([0.06], [n], [w], 2, [0.055])[0]
    assert out == pytest.approx(pricing.dirty_from_yield(cf, 0.055), abs=1e-9)

# ---- demand ----
def test_elasticity_recovers_true_value():
    p = np.linspace(90, 110, 50); qty = 5e5 * p ** -1.8
    assert demand.elasticity(p, qty)["elasticity"] == pytest.approx(-1.8, abs=1e-9)
def test_elasticity_needs_variation():
    with pytest.raises(ValueError):
        demand.elasticity([100, 100, 100], [1, 2, 3])

# ---- dashboard API ----
from bondengine import api
BASE = {"face": 1000, "coupon_rate": 0.07, "frequency": 2, "issue": "2024-03-15", "maturity": "2031-03-15",
        "settle": "2026-12-07", "day_count": "30/360", "mode": "price", "value": 0.075}
def test_api_price_matches_engine():
    out = api.compute(BASE)
    assert out["clean"] == "98.184789" and len(out["schedule"]) == 9 and len(out["curve"]) == 25
def test_api_yield_mode_round_trip():
    out = api.compute({**BASE, "mode": "yield", "value": 98.184789})
    assert out["yield"] == pytest.approx(0.075, abs=1e-6)
def test_api_bad_input_is_value_error():
    with pytest.raises(ValueError):
        api.compute({**BASE, "maturity": "2020-01-01"})
    with pytest.raises(ValueError):
        api.compute({"face": 1})
