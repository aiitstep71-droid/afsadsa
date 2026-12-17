"""Pricing strategies dispatched via a dictionary registry."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from .models import DeliveryType, DeliveryZone


@dataclass(frozen=True, slots=True)
class ZoneTariff:
    """Base price, per-kilogram rate, and estimated days for a zone."""

    base_price: float
    per_kg: float
    eta_days: int


class PricingStrategy(ABC):
    """Abstract base strategy for calculating base delivery cost and ETA."""

    @abstractmethod
    def calculate(self, zone: DeliveryZone, weight_kg: float) -> tuple[float, int]:
        """Return (base_cost, eta_days) for the given zone and weight."""


class ZoneTableStrategy(PricingStrategy):
    """Reusable tariff-table strategy keyed by delivery zone."""

    def __init__(
        self,
        tariffs: dict[DeliveryZone, ZoneTariff],
        fallback: ZoneTariff,
    ) -> None:
        self._tariffs = tariffs
        self._fallback = fallback

    def calculate(self, zone: DeliveryZone, weight_kg: float) -> tuple[float, int]:
        tariff = self._tariffs.get(zone, self._fallback)
        return tariff.base_price + weight_kg * tariff.per_kg, tariff.eta_days


class PickupStrategy(PricingStrategy):
    """Flat zone-independent pickup tariff."""

    _BASE_PRICE = 200.0
    _PER_KG = 40.0
    _ETA_DAYS = 2

    def calculate(self, zone: DeliveryZone, weight_kg: float) -> tuple[float, int]:
        del zone
        return self._BASE_PRICE + weight_kg * self._PER_KG, self._ETA_DAYS


class InternationalStrategy(PricingStrategy):
    """Tiered weight-based tariff for international shipping."""

    _HEAVY_THRESHOLD_KG = 20.0
    _LIGHT_TARIFF = ZoneTariff(base_price=4500.0, per_kg=780.0, eta_days=10)
    _HEAVY_TARIFF = ZoneTariff(base_price=6000.0, per_kg=950.0, eta_days=14)

    def calculate(self, zone: DeliveryZone, weight_kg: float) -> tuple[float, int]:
        del zone
        tariff = (
            self._HEAVY_TARIFF
            if weight_kg > self._HEAVY_THRESHOLD_KG
            else self._LIGHT_TARIFF
        )
        return tariff.base_price + weight_kg * tariff.per_kg, tariff.eta_days


STRATEGY_REGISTRY: dict[DeliveryType, PricingStrategy] = {
    DeliveryType.STANDARD: ZoneTableStrategy(
        tariffs={
            DeliveryZone.CITY: ZoneTariff(500.0, 120.0, 3),
            DeliveryZone.REGION: ZoneTariff(900.0, 180.0, 5),
            DeliveryZone.COUNTRY: ZoneTariff(1500.0, 260.0, 8),
        },
        fallback=ZoneTariff(2000.0, 300.0, 10),
    ),
    DeliveryType.EXPRESS: ZoneTableStrategy(
        tariffs={
            DeliveryZone.CITY: ZoneTariff(1200.0, 250.0, 1),
            DeliveryZone.REGION: ZoneTariff(1800.0, 320.0, 2),
            DeliveryZone.COUNTRY: ZoneTariff(2800.0, 450.0, 3),
        },
        fallback=ZoneTariff(3500.0, 500.0, 4),
    ),
    DeliveryType.COURIER: ZoneTableStrategy(
        tariffs={
            DeliveryZone.CITY: ZoneTariff(800.0, 150.0, 1),
            DeliveryZone.REGION: ZoneTariff(1400.0, 220.0, 3),
        },
        fallback=ZoneTariff(2200.0, 310.0, 5),
    ),
    DeliveryType.PICKUP: PickupStrategy(),
    DeliveryType.INTERNATIONAL: InternationalStrategy(),
}


def get_strategy(delivery_type: DeliveryType) -> PricingStrategy:
    """Look up a pricing strategy or raise ValueError for unsupported types."""
    strategy = STRATEGY_REGISTRY.get(delivery_type)
    if strategy is None:
        raise ValueError(f"Unsupported delivery type: {delivery_type}")
    return strategy
