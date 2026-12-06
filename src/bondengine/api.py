"""JSON-in / JSON-out wrapper used by the dashboard. Pure function, so it is easy to test."""
from datetime import date
from . import pricing, schedule, termsheet

def compute(p: dict) -> dict:
    try:
        ts = termsheet.from_dict({
            "face": p["face"], "coupon_rate": p["coupon_rate"], "frequency": p["frequency"],
            "issue": p["issue"], "maturity": p["maturity"], "day_count": p.get("day_count", "30/360"),
            "business_day": p.get("business_day", "following"), "holidays": p.get("holidays", [])})
        settle = date.fromisoformat(p["settle"])
        value = float(p["value"])
    except KeyError as e:
        raise ValueError(f"missing field: {e.args[0]}") from None
    except (TypeError, ValueError) as e:
        raise ValueError(str(e)) from None
    mode = p.get("mode", "price")
    cf = pricing.cashflows(ts, settle)
    if mode == "yield":
        y = pricing.yield_from_price(ts, settle, value)
    else:
        y = value
    px = pricing.price_from_yield(ts, settle, y)
    r = pricing.risk(ts, settle, y)
    face = float(ts.face)
    sched = schedule.payment_schedule(ts)
    due = {d for d in schedule.surrounding_coupons(ts, settle)[3]}
    rows = [{"coupon_date": u.isoformat(), "pay_date": a.isoformat(),
             "cashflow": round(amt * face / 100, 2)}
            for (u, a), amt in zip([s for s in sched if s[0] in due], cf.amounts)]
    curve = [{"y": y + dy / 10000, "p": float(pricing.price_from_yield(ts, settle, y + dy / 10000)["clean"])}
             for dy in range(-300, 301, 25) if 1 + (y + dy / 10000) / ts.frequency > 0]
    return {"clean": str(px["clean"]), "dirty": str(px["dirty"]), "accrued": str(px["accrued"]),
            "yield": y, "risk": r, "schedule": rows, "curve": curve}
