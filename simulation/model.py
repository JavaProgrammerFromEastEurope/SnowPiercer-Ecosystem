"""Local decision model. No hardware, real payments or external services."""
from dataclasses import dataclass
from typing import Optional


def label(value):
    return type(value) is str and bool(value.strip())


def natural(value, minimum=0):
    return type(value) is int and value >= minimum


@dataclass(frozen=True)
class Lot:
    code: str
    source: str
    kind: str
    quality_ok: bool
    expires: int

    def eligible(self, now):
        return (label(self.code) and label(self.source)
                and self.kind in ("crop", "fish", "livestock", "poultry")
                and self.quality_ok is True and natural(now)
                and natural(self.expires) and now < self.expires)


@dataclass(frozen=True)
class Welfare:
    lot: str
    observed: int
    valid_until: int
    nutrition: Optional[bool]
    water: Optional[bool]
    sanitation: Optional[bool]
    health: Optional[bool]
    source: str
    kind: str


def welfare_reasons(lot, now, report):
    if lot.kind == "crop":
        return ()
    if not isinstance(report, Welfare):
        return ("NO_REPORT",)
    if (report.lot, report.source, report.kind) != (lot.code, lot.source, lot.kind):
        return ("WRONG_SUBJECT",)
    if not (natural(now) and natural(report.observed) and natural(report.valid_until)
            and report.observed <= now < report.valid_until):
        return ("OUTSIDE_VALIDITY",)
    reasons = []
    for field in ("nutrition", "water", "sanitation", "health"):
        value = getattr(report, field)
        if value is not True:
            status = "missing" if value is None else "violation" if value is False else "invalid"
            reasons.append(f"{field}.{status}")
    return tuple(reasons)


def ready(lot, now, report=None):
    return (isinstance(lot, Lot) and lot.eligible(now)
            and not welfare_reasons(lot, now, report))
