"""Local decision model. No hardware, real payments or external services."""
from dataclasses import dataclass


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
