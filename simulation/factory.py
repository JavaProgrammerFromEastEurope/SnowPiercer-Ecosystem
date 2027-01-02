"""In-memory train factory. All times and positions are scenario inputs."""
from dataclasses import dataclass

from simulation.food import Lot, label


@dataclass(frozen=True)
class Farm:
    site: str
    kind: str
    zone: str
    owned: bool


class Registry:
    """One production kind per farm site in the initial scenario."""

    def __init__(self):
        self._sites = {}

    def register(self, farm):
        if not (isinstance(farm, Farm) and farm.owned is True
                and label(farm.site) and label(farm.zone)
                and farm.kind in ("crop", "fish", "livestock", "poultry")):
            return False
        return self._sites.setdefault(farm.site, farm) == farm

    def origin(self, lot):
        if isinstance(lot, Lot) and label(lot.source) and label(lot.code):
            farm = self._sites.get(lot.source)
            if farm and farm.kind == lot.kind:
                return farm
        return None
