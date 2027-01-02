"""Local checkout for packaged output of the mobile factory."""
from dataclasses import dataclass

from simulation.model import Lot, Welfare, label, natural, ready
from simulation.factory import Arrival, Farm, Intake, Registry, Window


@dataclass(frozen=True)
class Product:
    code: str
    quality_ok: bool
    packaged: bool
    expires: int

    def valid(self, now):
        return (label(self.code) and self.quality_ok is True and self.packaged is True
                and natural(now) and natural(self.expires) and now < self.expires)


@dataclass(frozen=True)
class Batch:
    inputs: tuple[str, ...]
    outputs: tuple[Product, ...]
    tick: int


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
    lot: Product
    route: Route
    cents: int
    created: int


@dataclass(frozen=True)
class Recall:
    source_code: str
    affected_codes: tuple[str, ...]
    orders: tuple[str, ...]
    dispatched: tuple[str, ...]


class Market(Intake):
    """Single-threaded, in-memory scenario. Times are integer model ticks."""
    def __init__(self, registry=None):
        super().__init__(registry if registry is not None else Registry())
        self._products = {}
        self._batches = {}
        self._used = set()
        self._recalled = {}
        self._children = {}
        self._orders = {}
        self._paid = {}
        self._receipts = set()
        self._sent = set()

    def _known(self, code):
        return code in self._products or self.received(code) is not None

    def recall_log(self):
        return tuple(self._recalled.values())

    def recall(self, code):
        """Freeze affected orders at first notice, including prior dispatches."""
        if not label(code) or not self._known(code):
            return False
        if code in self._recalled:
            return True
        affected = set()
        pending = [code]
        while pending:
            current = pending.pop()
            if current not in affected:
                affected.add(current)
                pending.extend(self._children.get(current, ()))
        keys = tuple(sorted(k for k, o in self._orders.items() if o.lot.code in affected))
        self._recalled[code] = Recall(code, tuple(sorted(affected)), keys,
                                      tuple(k for k in keys if k in self._sent))
        return True

    def _released(self, code, now, reports):
        pending = [code]
        checked = set()
        while pending:
            current = pending.pop()
            if current in checked:
                continue
            checked.add(current)
            if current in self._recalled:
                return False
            raw = self.received(current)
            if raw:
                report = reports.get(current) if isinstance(reports, dict) else reports
                if raw.planned.tick > now or not ready(raw.lot, now, report):
                    return False
            else:
                batch = self._batches.get(current)
                if not batch or batch.tick > now or not self._products[current].valid(now):
                    return False
                pending.extend(batch.inputs)
        return True

    def produce(self, batch, reports=None):
        """Consume inputs once. Each output represents one sealed sellable unit."""
        if not (isinstance(batch, Batch) and natural(batch.tick)
                and type(batch.inputs) is tuple and batch.inputs
                and type(batch.outputs) is tuple and batch.outputs
                and all(label(code) for code in batch.inputs)
                and len(set(batch.inputs)) == len(batch.inputs)):
            return False
        reserved = {o.lot.code for o in self._orders.values()}
        for code in batch.inputs:
            if code in self._used or code in reserved or not self._released(code, batch.tick, reports):
                return False
        for item in batch.outputs:
            if not isinstance(item, Product) or not item.valid(batch.tick) or self._known(item.code):
                return False
        if len({item.code for item in batch.outputs}) != len(batch.outputs):
            return False
        self._used.update(batch.inputs)
        children = tuple(item.code for item in batch.outputs)
        for parent in batch.inputs:
            self._children[parent] = children
        for item in batch.outputs:
            self._products[item.code] = item
            self._batches[item.code] = batch
        return True

    def _sellable(self, item, now, reports):
        return (isinstance(item, Product) and item.valid(now)
                and item == self._products.get(item.code) and item.code not in self._used
                and self._released(item.code, now, reports))

    def reserve(self, order, report=None):
        if not (isinstance(order, Order) and label(order.key)
                and natural(order.cents, 1) and isinstance(order.route, Route)
                and order.route.available() and self._sellable(order.lot, order.created, report)):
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
        if not self._sellable(order.lot, now, report) or receipt in self._receipts:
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
        if not self._sellable(order.lot, now, report) or cold_chain_ok is not True:
            return "QUALITY_HOLD"
        if not isinstance(route, Route) or route != order.route or not route.available():
            return "ROUTE_HOLD"
        self._sent.add(key)
        return "SIMULATED_DISPATCH"


def demo():
    lot = Lot("F1", "pond-4", "fish", True, 80)
    welfare = Welfare("F1", 1, 50, True, True, True, True, "pond-4", "fish")
    route = Route("locker-2", 900, 1000, 400, 500, True)
    market = Market()
    market.registry.register(Farm("pond-4", "fish", "lake", True))
    window = Window(1, 1, "dock", "lake", True)
    market.schedule(window)
    market.receive(Arrival("in-1", lot, window, "ack"), 1, welfare)
    product = Product("box", True, True, 80)
    market.produce(Batch(("F1",), (product,), 2), welfare)
    order = Order("A1", product, route, 500, 2)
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
