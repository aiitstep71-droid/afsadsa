"""Business logic service isolated from I/O and global state."""

from collections.abc import Callable
from dataclasses import dataclass

from .models import (
    HIGH_VALUE_INSURANCE_RATE,
    HIGH_VALUE_THRESHOLD,
    LOW_VALUE_INSURANCE_RATE,
    LOW_VALUE_THRESHOLD,
    URGENT_MULTIPLIER,
    VAT_RATE,
    DeliveryType,
    OrderRecord,
    OrderRequest,
    PriceBreakdown,
)
from .storage import InMemoryOrderStorage, OrderStorage
from .strategies import PricingStrategy, get_strategy


@dataclass(frozen=True, slots=True)
class PromoRule:
    """Minimum subtotal threshold and discount computation for a promo code."""

    min_base_cost: float
    compute: Callable[[float], float]


PROMO_RULES: dict[str, PromoRule] = {
    "SAVE10": PromoRule(min_base_cost=2000.0, compute=lambda cost: cost * 0.10),
    "VIP20": PromoRule(min_base_cost=5000.0, compute=lambda cost: cost * 0.20),
    "FIRST500": PromoRule(min_base_cost=1500.0, compute=lambda _cost: 500.0),
}


def calculate_insurance(declared_value: float) -> float:
    """Calculate cargo insurance based on declared value tiers."""
    if declared_value > HIGH_VALUE_THRESHOLD:
        return declared_value * HIGH_VALUE_INSURANCE_RATE
    if declared_value > LOW_VALUE_THRESHOLD:
        return declared_value * LOW_VALUE_INSURANCE_RATE
    return 0.0


def calculate_discount(base_cost: float, promo_code: str) -> float:
    """Apply a promo code rule when the base cost meets the minimum threshold."""
    rule = PROMO_RULES.get(promo_code.strip().upper())
    if rule is None or base_cost < rule.min_base_cost:
        return 0.0
    return rule.compute(base_cost)


class DeliveryService:
    """Service that calculates delivery prices and persists created orders."""

    def __init__(
        self,
        storage: OrderStorage | None = None,
        strategy_resolver: Callable[[DeliveryType], PricingStrategy] = get_strategy,
    ) -> None:
        self._storage = storage if storage is not None else InMemoryOrderStorage()
        self._strategy_resolver = strategy_resolver

    def calculate_price(self, request: OrderRequest) -> PriceBreakdown:
        """Validate the request and compute a full price breakdown without side effects."""
        request.validate()
        strategy = self._strategy_resolver(request.delivery_type)
        base_cost, eta_days = strategy.calculate(request.zone, request.weight_kg)

        if request.urgent:
            base_cost *= URGENT_MULTIPLIER
            eta_days = max(1, eta_days - 1)

        insurance = calculate_insurance(request.declared_value)
        discount = calculate_discount(base_cost, request.promo_code)
        subtotal = base_cost + insurance - discount
        tax = subtotal * VAT_RATE
        total = round(subtotal + tax, 2)

        return PriceBreakdown(
            base_cost=round(base_cost, 2),
            insurance=round(insurance, 2),
            discount=round(discount, 2),
            tax=round(tax, 2),
            total=total,
            eta_days=eta_days,
        )

    def create_order(self, request: OrderRequest) -> OrderRecord:
        """Calculate pricing, persist the new order record, and return it."""
        breakdown = self.calculate_price(request)
        record = OrderRecord(
            customer_name=request.customer_name.strip(),
            delivery_type=request.delivery_type,
            zone=request.zone,
            weight_kg=request.weight_kg,
            declared_value=request.declared_value,
            promo_code=request.promo_code.strip().upper(),
            urgent=request.urgent,
            breakdown=breakdown,
        )
        self._storage.save(record)
        return record

    def list_orders(self) -> list[dict[str, object]]:
        """Return all persisted orders."""
        return self._storage.list_all()
