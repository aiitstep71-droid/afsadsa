import json
import os
import sys
import math
import datetime
import random

# Глобальное состояние (проблема 7: нулевая тестируемость)
ORDERS_DB = []
LAST_TOTAL = 0
DEBUG_MODE = True
LOG_FILE = "orders_legacy.json"


# Проблема 5: изменяемый аргумент по умолчанию
def add_order_to_history(order, items=[]):
    items.append(order)
    ORDERS_DB.append(order)
    return items


# Проблема 1 (God-функция > 50 строк), проблема 2 (сложные if/elif >= 4),
# проблема 3 (магические числа/строки), проблема 4 (дублирование),
# проблема 5 (голый except, нет with), проблема 6 (нет типов, старое форматирование),
# проблема 7 (print и глобальные переменные внутри бизнес-логики)
def process_delivery_order(customer_name, delivery_type, zone, weight, declared_value, promo_code="", urgent=False):
    global LAST_TOTAL
    unused_temp = 12345
    errors = []

    if customer_name == "" or customer_name == None:
        errors.append("empty name")
    if weight <= 0 or weight > 500:
        errors.append("bad weight")
    if declared_value < 0:
        errors.append("bad value")

    if len(errors) > 0:
        print("ERRORS: %s" % (", ".join(errors)))
        return None

    base_cost = 0
    eta_days = 0

    # Цепочка if/elif/else на 5+ веток (проблема 2) и магические числа (проблема 3)
    if delivery_type == "standard":
        if zone == "city":
            base_cost = 500 + weight * 120
            eta_days = 3
        elif zone == "region":
            base_cost = 900 + weight * 180
            eta_days = 5
        elif zone == "country":
            base_cost = 1500 + weight * 260
            eta_days = 8
        else:
            base_cost = 2000 + weight * 300
            eta_days = 10
    elif delivery_type == "express":
        if zone == "city":
            base_cost = 1200 + weight * 250
            eta_days = 1
        elif zone == "region":
            base_cost = 1800 + weight * 320
            eta_days = 2
        elif zone == "country":
            base_cost = 2800 + weight * 450
            eta_days = 3
        else:
            base_cost = 3500 + weight * 500
            eta_days = 4
    elif delivery_type == "courier":
        if zone == "city":
            base_cost = 800 + weight * 150
            eta_days = 1
        elif zone == "region":
            base_cost = 1400 + weight * 220
            eta_days = 3
        else:
            base_cost = 2200 + weight * 310
            eta_days = 5
    elif delivery_type == "pickup":
        base_cost = 200 + weight * 40
        eta_days = 2
    elif delivery_type == "international":
        if weight > 20:
            base_cost = 6000 + weight * 950
            eta_days = 14
        else:
            base_cost = 4500 + weight * 780
            eta_days = 10
    else:
        print("Unknown delivery type: {}".format(delivery_type))
        return None

    # Дублирование расчёта страховки и скидки (проблема 4)
    insurance = 0
    if declared_value > 10000:
        insurance = declared_value * 0.02
    elif declared_value > 1000:
        insurance = declared_value * 0.01

    if urgent == True:
        base_cost = base_cost * 1.35
        if eta_days > 1:
            eta_days = eta_days - 1

    discount = 0
    if promo_code == "SAVE10":
        if base_cost >= 2000:
            discount = base_cost * 0.10
    elif promo_code == "VIP20":
        if base_cost >= 5000:
            discount = base_cost * 0.20
    elif promo_code == "FIRST500":
        if base_cost >= 1500:
            discount = 500

    subtotal = base_cost + insurance - discount
    tax = subtotal * 0.12
    total = round(subtotal + tax, 2)
    LAST_TOTAL = total

    order = {
        "customer": customer_name,
        "type": delivery_type,
        "zone": zone,
        "weight": weight,
        "declared_value": declared_value,
        "promo_code": promo_code,
        "urgent": urgent,
        "base_cost": round(base_cost, 2),
        "insurance": round(insurance, 2),
        "discount": round(discount, 2),
        "tax": round(tax, 2),
        "total": total,
        "eta_days": eta_days,
        "status": "CREATED",
        "created_at": str(datetime.datetime.now()),
    }

    add_order_to_history(order)

    # Работа с файлом без контекстного менеджера и голый except (проблема 5)
    try:
        f = open(LOG_FILE, "w", encoding="utf-8")
        f.write(json.dumps(ORDERS_DB, ensure_ascii=False, indent=2))
        f.close()
    except:
        print("Failed to save order!")

    print("Order created for %s | Total: %.2f KZT | ETA: %d days" % (customer_name, total, eta_days))
    return order


# Дублирование логики расчёта (проблема 4) — копия блока из process_delivery_order
def estimate_quick_price(delivery_type, zone, weight, declared_value, promo_code=""):
    price = 0
    if delivery_type == "standard":
        if zone == "city":
            price = 500 + weight * 120
        elif zone == "region":
            price = 900 + weight * 180
        else:
            price = 1500 + weight * 260
    elif delivery_type == "express":
        if zone == "city":
            price = 1200 + weight * 250
        elif zone == "region":
            price = 1800 + weight * 320
        else:
            price = 2800 + weight * 450
    elif delivery_type == "courier":
        price = 800 + weight * 150
    elif delivery_type == "pickup":
        price = 200 + weight * 40
    elif delivery_type == "international":
        if weight > 20:
            price = 6000 + weight * 950
        else:
            price = 4500 + weight * 780
    else:
        return 0

    ins = 0
    if declared_value > 10000:
        ins = declared_value * 0.02
    elif declared_value > 1000:
        ins = declared_value * 0.01

    disc = 0
    if promo_code == "SAVE10":
        if price >= 2000:
            disc = price * 0.10
    elif promo_code == "VIP20":
        if price >= 5000:
            disc = price * 0.20
    elif promo_code == "FIRST500":
        if price >= 1500:
            disc = 500

    sub = price + ins - disc
    tax = sub * 0.12
    return round(sub + tax, 2)


def load_orders_legacy():
    global ORDERS_DB
    try:
        f = open(LOG_FILE, "r", encoding="utf-8")
        data = f.read()
        f.close()
        ORDERS_DB = json.loads(data)
    except:
        ORDERS_DB = []
    return ORDERS_DB


def run_cli():
    print("=== LEGACY DELIVERY SERVICE v1 ===")
    name = input("Customer name: ")
    d_type = input("Delivery type (standard/express/courier/pickup/international): ")
    zone = input("Zone (city/region/country): ")
    weight = float(input("Weight (kg): "))
    value = float(input("Declared value (KZT): "))
    promo = input("Promo code (optional): ")
    urgent_raw = input("Urgent? (y/n): ")
    urgent = urgent_raw == "y"
    result = process_delivery_order(name, d_type, zone, weight, value, promo, urgent)
    if result != None:
        print("Saved with status: {}".format(result["status"]))


if __name__ == "__main__":
    run_cli()
