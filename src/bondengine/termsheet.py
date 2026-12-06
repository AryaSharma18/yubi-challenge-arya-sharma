"""Term sheet parsing and validation. Bad input raises ValueError with a clear message."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import json
from .daycount import CONVENTIONS

@dataclass(frozen=True)
class TermSheet:
    face: Decimal
    coupon_rate: Decimal      # annual, e.g. 0.07 for 7%
    frequency: int            # coupons per year: 1, 2, 4, 12
    issue: date
    maturity: date
    day_count: str = "30/360"
    business_day: str = "following"   # none | following | modified_following | preceding
    holidays: frozenset = frozenset()

    def validate(self) -> "TermSheet":
        if self.face <= 0:
            raise ValueError("face must be positive")
        if self.coupon_rate < 0:
            raise ValueError("coupon_rate cannot be negative")
        if self.frequency not in (1, 2, 4, 12):
            raise ValueError("frequency must be 1, 2, 4 or 12")
        if self.maturity <= self.issue:
            raise ValueError("maturity must be after issue")
        if self.day_count not in CONVENTIONS:
            raise ValueError(f"day_count must be one of {CONVENTIONS}")
        if self.business_day not in ("none", "following", "modified_following", "preceding"):
            raise ValueError("unknown business_day rule")
        return self

def from_dict(d: dict) -> TermSheet:
    try:
        ts = TermSheet(
            face=Decimal(str(d["face"])),
            coupon_rate=Decimal(str(d["coupon_rate"])),
            frequency=int(d["frequency"]),
            issue=date.fromisoformat(d["issue"]),
            maturity=date.fromisoformat(d["maturity"]),
            day_count=d.get("day_count", "30/360"),
            business_day=d.get("business_day", "following"),
            holidays=frozenset(date.fromisoformat(h) for h in d.get("holidays", [])),
        )
    except KeyError as e:
        raise ValueError(f"missing term sheet field: {e.args[0]}") from None
    except (TypeError, ArithmeticError) as e:
        raise ValueError(f"invalid term sheet value: {e}") from None
    return ts.validate()

def load(path: str) -> TermSheet:
    with open(path) as f:
        return from_dict(json.load(f))
