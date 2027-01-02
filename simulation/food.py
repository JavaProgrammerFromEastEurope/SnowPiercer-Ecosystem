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


@dataclass(frozen=True)
class Route:
    destination: str
    distance_m: int
    service_radius_m: int
    payload_g: int
    capacity_g: int
    allowed: bool

    def available(self):
        return (label(self.destination) and self.allowed is True
                and all(natural(x, 1) for x in (self.distance_m, self.service_radius_m,
                                                self.payload_g, self.capacity_g))
                and self.distance_m <= self.service_radius_m
                and self.payload_g <= self.capacity_g)


@dataclass(frozen=True)
class Order:
    key: str
    lot: Lot
    route: Route
    cents: int
    created: int


class Market:
    """Single-threaded, in-memory scenario. Times are integer model ticks."""
    def __init__(self):
        self._orders = {}
        self._paid = {}
        self._receipts = set()
        self._sent = set()

    def reserve(self, order, report=None):
        if not (isinstance(order, Order) and label(order.key)
                and natural(order.cents, 1) and isinstance(order.route, Route)
                and order.route.available() and ready(order.lot, order.created, report)):
            return False
        if order.key in self._orders:
            return self._orders[order.key] == order
        if any(o.lot.code == order.lot.code for o in self._orders.values()):
            return False
        self._orders[order.key] = order
        return True

    def pay(self, key, receipt, cents, now, report=None):
        if not (label(key) and label(receipt) and natural(cents, 1) and natural(now)):
            return False
        order = self._orders.get(key)
        if not order or order.cents != cents or now < order.created:
            return False
        if key in self._paid:
            return self._paid[key] == (receipt, now)
        if not ready(order.lot, now, report) or receipt in self._receipts:
            return False
        self._paid[key] = (receipt, now)
        self._receipts.add(receipt)
        return True

    def dispatch(self, key, now, route, report=None, *, cold_chain_ok=False):
        """Return a model event only. A refusal never consumes the delivery."""
        if not label(key) or key not in self._paid:
            return "PAYMENT_REQUIRED"
        if key in self._sent:
            return "DUPLICATE"
        order = self._orders[key]
        if not natural(now) or now < self._paid[key][1]:
            return "CLOCK_HOLD"
        if not ready(order.lot, now, report) or cold_chain_ok is not True:
            return "QUALITY_HOLD"
        if not isinstance(route, Route) or route != order.route or not route.available():
            return "ROUTE_HOLD"
        self._sent.add(key)
        return "SIMULATED_DISPATCH"


def demo():
    lot = Lot("F1", "pond-4", "fish", True, 80)
    welfare = Welfare("F1", 1, 50, True, True, True, True, "pond-4", "fish")
    route = Route("locker-2", 900, 1000, 400, 500, True)
    order = Order("A1", lot, route, 500, 2)
    market = Market()
    return dict(reserved=market.reserve(order, welfare),
                unpaid=market.dispatch("A1", 3, route, welfare, cold_chain_ok=True),
                paid=market.pay("A1", "mock-1", 500, 4, welfare),
                hold=market.dispatch("A1", 5, route, welfare),
                event=market.dispatch("A1", 6, route, welfare, cold_chain_ok=True),
                repeat=market.dispatch("A1", 7, route, welfare, cold_chain_ok=True),
                operationalReady=False)


if __name__ == "__main__":
    import json
    print(json.dumps(demo(), sort_keys=True))
