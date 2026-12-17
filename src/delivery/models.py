"""Domain models, enums, and constants for the delivery service."""

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import StrEnum

MAX_WEIGHT_KG = 500.0
VAT_RATE = 0.12
URGENT_MULTIPLIER = 1.35

HIGH_VALUE_THRESHOLD = 10_000.0
HIGH_VALUE_INSURANCE_RATE = 0.02
LOW_VALUE_THRESHOLD = 1_000.0
LOW_VALUE_INSURANCE_RATE = 0.01


class DeliveryType(StrEnum):
    """Supported delivery methods."""

    STANDARD = "standard"
    EXPRESS = "express"
    COURIER = "courier"
    PICKUP = "pickup"
    INTERNATIONAL = "international"


class DeliveryZone(StrEnum):
    """Supported delivery zones."""

    CITY = "city"
    REGION = "region"
    COUNTRY = "country"
    OTHER = "other"


class OrderStatus(StrEnum):
    """Lifecycle statuses for a delivery order."""

    CREATED = "CREATED"


@dataclass(frozen=True, slots=True)
class OrderRequest:
    """Validated input data required to calculate and create an order."""

    customer_name: str
    delivery_type: DeliveryType
    zone: DeliveryZone
    weight_kg: float
    declared_value: float = 0.0
    promo_code: str = ""
    urgent: bool = False

    def validate(self) -> None:
        """Raise ValueError if any request field violates domain constraints."""
        if not self.customer_name.strip():
            raise ValueError("Customer name must not be empty.")
        if self.weight_kg <= 0 or self.weight_kg > MAX_WEIGHT_KG:
            raise ValueError(f"Weight must be between 0 and {MAX_WEIGHT_KG:g} kg.")
        if self.declared_value < 0:
            raise ValueError("Declared value must not be negative.")


@dataclass(frozen=True, slots=True)
class PriceBreakdown:
    """Detailed cost calculation result for a delivery order."""

    base_cost: float
    insurance: float
    discount: float
    tax: float
    total: float
    eta_days: int


@dataclass(frozen=True, slots=True)
class OrderRecord:
    """Persisted representation of a completed delivery order."""

    customer_name: str
    delivery_type: DeliveryType
    zone: DeliveryZone
    weight_kg: float
    declared_value: float
    promo_code: str
    urgent: bool
    breakdown: PriceBreakdown
    status: OrderStatus = OrderStatus.CREATED
    created_at: str = ""

    def __post_init__(self) -> None:
        if not self.created_at:
            object.__setattr__(self, "created_at", datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, object]:
        """Serialize the order record into a JSON-compatible dictionary."""
        data = asdict(self)
        data["delivery_type"] = self.delivery_type.value
        data["zone"] = self.zone.value
        data["status"] = self.status.value
        return data
