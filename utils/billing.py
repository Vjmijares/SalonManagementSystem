"""
Bill calculation helper.

Laboratory Activity 16 - Develop Automatic Service Charge Calculation

    Subtotal     = sum of the service prices
    Discount     = Subtotal x Discount Rate
    Total Amount = Subtotal - Discount + Additional Charges

All money is handled with Decimal (never float) and rounded to the nearest
centavo, so totals are exact. The payment module (Laboratory Activity 17)
reuses calculate_bill() so the amount charged always matches this page.

Place this file at: utils/billing.py
"""
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def money(value):
    """Round any number to centavos (half-up, the way a cashier would)."""
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_bill(prices, discount_rate=0, additional=0):
    """
    prices         - the price of each service on the appointment
    discount_rate  - percent, e.g. 10 means 10%
    additional     - extra charges in pesos (products, rush fee, ...)

    Returns a dict: subtotal, discount_rate, discount, additional, total.
    """
    subtotal = money(sum((Decimal(p) for p in prices), Decimal("0")))
    rate = Decimal(discount_rate)
    discount = money(subtotal * rate / Decimal("100"))
    additional = money(additional)
    total = money(subtotal - discount + additional)
    return {
        "subtotal": subtotal,
        "discount_rate": rate,
        "discount": discount,
        "additional": additional,
        "total": total,
    }
