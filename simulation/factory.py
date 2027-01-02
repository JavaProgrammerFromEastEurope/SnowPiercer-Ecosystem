"""In-memory train factory. All times and positions are scenario inputs."""
from dataclasses import dataclass

from simulation.model import Lot, label, natural, welfare_reasons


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


@dataclass(frozen=True)
class Window:
    revision: int
    tick: int
    position: str
    zone: str
    open: bool

    def valid(self):
        return (natural(self.revision) and natural(self.tick)
                and label(self.position) and label(self.zone)
                and type(self.open) is bool)


@dataclass(frozen=True)
class Arrival:
    trip: str
    lot: Lot
    planned: Window
    confirmation: str


class Intake:
    """A scenario supplies the latest predicted train position at handoff."""

    def __init__(self, registry):
        self.registry = registry
        self._alerts = {}
        self._windows = {}
        self._received = {}
        self._trips = set()
        self._confirmations = set()

    def schedule(self, window):
        if not isinstance(window, Window) or not window.valid():
            return False
        previous = self._windows.get(window.tick)
        if previous and window.revision <= previous.revision:
            return window == previous
        self._windows[window.tick] = window
        return True

    def alerts(self):
        return tuple(self._alerts)

    def received(self, code):
        return self._received.get(code)

    def _known(self, code):
        return self.received(code) is not None

    def receive(self, arrival, now, report=None):
        if not (isinstance(arrival, Arrival) and label(arrival.trip)
                and label(arrival.confirmation) and natural(now)
                and isinstance(arrival.planned, Window) and arrival.planned.valid()):
            return "INVALID"
        lot = arrival.lot
        farm = self.registry.origin(lot)
        if not farm:
            return "SOURCE_HOLD"
        previous = self.received(lot.code)
        if previous == arrival:
            return "REPLAY"
        if self._known(lot.code) or arrival.trip in self._trips or arrival.confirmation in self._confirmations:
            return "CONFLICT"
        window = arrival.planned
        if (window != self._windows.get(now) or not window.open
                or farm.zone != window.zone):
            return "WINDOW_HOLD"
        reasons = welfare_reasons(lot, now, report)
        if reasons:
            self._alerts[(now, lot.code, lot.source, lot.kind, reasons)] = None
        if reasons or not lot.eligible(now):
            return "QUALITY_HOLD"
        self._received[lot.code] = arrival
        self._trips.add(arrival.trip)
        self._confirmations.add(arrival.confirmation)
        return "ON_BOARD"
