"""Command-line entry point for the delivery service."""

from pathlib import Path

from .models import DeliveryType, DeliveryZone, OrderRequest
from .service import DeliveryService
from .storage import JsonOrderStorage


def build_request_from_input() -> OrderRequest:
    """Collect order parameters interactively from stdin."""
    customer_name = input("Customer name: ")
    delivery_type = DeliveryType(
        input("Delivery type (standard/express/courier/pickup/international): ").strip()
    )
    zone = DeliveryZone(input("Zone (city/region/country/other): ").strip())
    weight_kg = float(input("Weight (kg): "))
    declared_value = float(input("Declared value (KZT): "))
    promo_code = input("Promo code (optional): ").strip()
    urgent = input("Urgent? (y/n): ").strip().lower() == "y"
    return OrderRequest(
        customer_name=customer_name,
        delivery_type=delivery_type,
        zone=zone,
        weight_kg=weight_kg,
        declared_value=declared_value,
        promo_code=promo_code,
        urgent=urgent,
    )


def main(storage_path: Path | str = "orders.json") -> None:
    """Run the interactive CLI workflow."""
    print("=== DELIVERY SERVICE v2 ===")
    try:
        request = build_request_from_input()
        service = DeliveryService(storage=JsonOrderStorage(storage_path))
        order = service.create_order(request)
    except ValueError as err:
        print(f"Input error: {err}")
        return

    print(
        f"Order created for {order.customer_name} | "
        f"Total: {order.breakdown.total:.2f} KZT | "
        f"ETA: {order.breakdown.eta_days} days | "
        f"Status: {order.status.value}"
    )


if __name__ == "__main__":
    main()
