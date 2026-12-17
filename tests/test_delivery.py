"""Unit tests for the refactored delivery service (pytest)."""

from pathlib import Path

import pytest

from delivery import (
    DeliveryService,
    DeliveryType,
    DeliveryZone,
    InMemoryOrderStorage,
    JsonOrderStorage,
    OrderRequest,
    OrderStatus,
)
from delivery.service import calculate_discount, calculate_insurance
from delivery.strategies import get_strategy


def test_standard_city_order_calculation() -> None:
    service = DeliveryService()
    request = OrderRequest(
        customer_name="Alibek",
        delivery_type=DeliveryType.STANDARD,
        zone=DeliveryZone.CITY,
        weight_kg=2.0,
        declared_value=0.0,
    )
    breakdown = service.calculate_price(request)

    assert breakdown.base_cost == 740.0
    assert breakdown.insurance == 0.0
    assert breakdown.discount == 0.0
    assert breakdown.tax == 88.8
    assert breakdown.total == 828.8
    assert breakdown.eta_days == 3


def test_express_urgent_reduces_eta_and_applies_multiplier() -> None:
    service = DeliveryService()
    request = OrderRequest(
        customer_name="Dana",
        delivery_type=DeliveryType.EXPRESS,
        zone=DeliveryZone.REGION,
        weight_kg=3.0,
        urgent=True,
    )
    breakdown = service.calculate_price(request)

    # base = 1800 + 3 * 320 = 2760 -> urgent = 3726.0
    assert breakdown.base_cost == 3726.0
    assert breakdown.eta_days == 1
    assert breakdown.total == round(3726.0 * 1.12, 2)


def test_urgent_eta_never_drops_below_one_day() -> None:
    service = DeliveryService()
    request = OrderRequest(
        customer_name="Timur",
        delivery_type=DeliveryType.COURIER,
        zone=DeliveryZone.CITY,
        weight_kg=1.0,
        urgent=True,
    )
    breakdown = service.calculate_price(request)

    assert breakdown.eta_days == 1


def test_pickup_ignores_zone() -> None:
    service = DeliveryService()
    city = service.calculate_price(
        OrderRequest("Aida", DeliveryType.PICKUP, DeliveryZone.CITY, 5.0)
    )
    country = service.calculate_price(
        OrderRequest("Aida", DeliveryType.PICKUP, DeliveryZone.COUNTRY, 5.0)
    )

    assert city == country
    assert city.base_cost == 400.0
    assert city.eta_days == 2


def test_international_weight_tier_boundary() -> None:
    service = DeliveryService()
    light = service.calculate_price(
        OrderRequest("Max", DeliveryType.INTERNATIONAL, DeliveryZone.OTHER, 20.0)
    )
    heavy = service.calculate_price(
        OrderRequest("Max", DeliveryType.INTERNATIONAL, DeliveryZone.OTHER, 20.1)
    )

    assert light.eta_days == 10
    assert heavy.eta_days == 14
    assert heavy.base_cost > light.base_cost


@pytest.mark.parametrize(
    ("declared_value", "expected"),
    [
        (0.0, 0.0),
        (1000.0, 0.0),
        (1000.01, 10.0001),
        (10000.0, 100.0),
        (10000.01, 200.0002),
    ],
)
def test_insurance_tier_boundaries(declared_value: float, expected: float) -> None:
    assert calculate_insurance(declared_value) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("base_cost", "promo_code", "expected"),
    [
        (1999.99, "SAVE10", 0.0),
        (2000.0, "save10", 200.0),
        (4999.99, "VIP20", 0.0),
        (5000.0, " VIP20 ", 1000.0),
        (1499.99, "FIRST500", 0.0),
        (1500.0, "FIRST500", 500.0),
        (10000.0, "UNKNOWN", 0.0),
    ],
)
def test_promo_code_thresholds_and_normalization(
    base_cost: float,
    promo_code: str,
    expected: float,
) -> None:
    assert calculate_discount(base_cost, promo_code) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("customer_name", "weight_kg", "declared_value"),
    [
        ("", 1.0, 0.0),
        ("   ", 1.0, 0.0),
        ("Ali", 0.0, 0.0),
        ("Ali", -5.0, 0.0),
        ("Ali", 500.1, 0.0),
        ("Ali", 1.0, -100.0),
    ],
)
def test_invalid_order_request_raises_value_error(
    customer_name: str,
    weight_kg: float,
    declared_value: float,
) -> None:
    service = DeliveryService()
    request = OrderRequest(
        customer_name=customer_name,
        delivery_type=DeliveryType.STANDARD,
        zone=DeliveryZone.CITY,
        weight_kg=weight_kg,
        declared_value=declared_value,
    )
    with pytest.raises(ValueError):
        service.calculate_price(request)


def test_unknown_strategy_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Unsupported delivery type"):
        get_strategy("drone")  # type: ignore[arg-type]


def test_max_weight_boundary_is_accepted() -> None:
    service = DeliveryService()
    request = OrderRequest("Ali", DeliveryType.STANDARD, DeliveryZone.CITY, 500.0)
    breakdown = service.calculate_price(request)

    assert breakdown.base_cost == 500.0 + 500.0 * 120.0


def test_separate_services_do_not_share_state() -> None:
    first = DeliveryService(storage=InMemoryOrderStorage())
    second = DeliveryService(storage=InMemoryOrderStorage())
    request = OrderRequest("Sasha", DeliveryType.STANDARD, DeliveryZone.CITY, 1.0)

    order = first.create_order(request)

    assert order.status == OrderStatus.CREATED
    assert len(first.list_orders()) == 1
    assert len(second.list_orders()) == 0


def test_json_storage_persists_and_reads_orders(tmp_path: Path) -> None:
    storage_file = tmp_path / "orders.json"
    storage = JsonOrderStorage(storage_file)
    service = DeliveryService(storage=storage)
    request = OrderRequest("Aruzhan", DeliveryType.EXPRESS, DeliveryZone.CITY, 2.0)

    service.create_order(request)
    reloaded = JsonOrderStorage(storage_file).list_all()

    assert len(reloaded) == 1
    assert reloaded[0]["customer_name"] == "Aruzhan"
    assert reloaded[0]["delivery_type"] == "express"
    assert reloaded[0]["status"] == "CREATED"
