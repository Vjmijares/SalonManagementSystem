"""
Laboratory Activity 35 - Implement System-Wide Validation

Small validation functions shared by the whole system. Each one returns an
error message (a string) when the value is invalid, or None when it is fine.
They don't touch the request, so they are easy to test one by one (the
Validation page and Lab 37's unit tests call them directly).
"""
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

MAX_PRICE = Decimal("100000")
MAX_PAYMENT = Decimal("1000000")
MAX_DAYS_AHEAD = 180                 # bookings up to about 6 months ahead
MIN_DURATION, MAX_DURATION = 5, 600  # minutes
PAYMENT_METHODS = ("cash", "debit_card", "credit_card", "e_wallet")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-zÑñ .'\-]+$")


# ---- 1. Empty fields ------------------------------------------------------------

def required(value, label):
    if value is None or not str(value).strip():
        return f"{label} is required."
    return None


def person_name(value, label):
    error = required(value, label)
    if error:
        return error
    value = value.strip()
    if len(value) < 2:
        return f"{label} must be at least 2 characters."
    if len(value) > 80:
        return f"{label} must be 80 characters or fewer."
    if not NAME_RE.match(value):
        return f"{label} can only contain letters, spaces, periods, apostrophes and hyphens."
    return None


# ---- 2. Contact numbers -----------------------------------------------------------

def normalize_phone(value):
    """'0917 123 4567', '0917-123-4567', '+63 917 123 4567' -> '09171234567'"""
    digits = re.sub(r"[\s\-()]", "", value or "")
    if digits.startswith("+63"):
        digits = "0" + digits[3:]
    elif digits.startswith("63") and len(digits) == 12:
        digits = "0" + digits[2:]
    return digits


def contact_number(value, label="Contact number", is_required=True):
    if not (value or "").strip():
        return f"{label} is required." if is_required else None
    digits = normalize_phone(value)
    if not digits.isdigit():
        return f"{label} can only contain numbers (spaces, dashes and +63 are allowed)."
    if not re.fullmatch(r"09\d{9}", digits):
        return f"{label} must be a Philippine mobile number: 11 digits starting with 09 (e.g. 0917 123 4567)."
    return None


def email(value, is_required=False):
    if not (value or "").strip():
        return "Email is required." if is_required else None
    if not EMAIL_RE.match(value.strip()):
        return "Email address is not valid (example: name@example.com)."
    return None


# ---- 4. Service prices and durations ------------------------------------------------

def _decimal(value):
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def service_price(value):
    error = required(value, "Price")
    if error:
        return error
    price = _decimal(value)
    if price is None:
        return "Price must be a number (example: 250 or 250.50)."
    if price <= 0:
        return "Price must be more than ₱0.00."
    if price > MAX_PRICE:
        return f"Price can't be more than ₱{MAX_PRICE:,.2f}."
    if price != price.quantize(Decimal("0.01")):
        return "Price can have at most 2 decimal places."
    return None


def service_duration(value):
    error = required(value, "Duration")
    if error:
        return error
    raw = str(value).strip()
    if not raw.isdigit():
        return "Duration must be a whole number of minutes."
    minutes = int(raw)
    if minutes < MIN_DURATION or minutes > MAX_DURATION:
        return f"Duration must be between {MIN_DURATION} and {MAX_DURATION} minutes."
    return None


# ---- 5. Appointment dates ---------------------------------------------------------

def appointment_datetime(date_raw, time_raw, now=None):
    """Returns (error, date, time)."""
    now = now or datetime.now()
    if not (date_raw or "").strip():
        return "Appointment date is required.", None, None
    if not (time_raw or "").strip():
        return "Appointment time is required.", None, None
    try:
        day = datetime.strptime(date_raw.strip(), "%Y-%m-%d").date()
    except ValueError:
        return "Appointment date is not a valid date.", None, None
    try:
        start = datetime.strptime(time_raw.strip()[:5], "%H:%M").time()
    except ValueError:
        return "Appointment time is not a valid time.", None, None
    if day < now.date():
        return "Appointment date can't be in the past.", None, None
    if day == now.date() and start <= now.time():
        return "That time has already passed today. Pick a later time.", None, None
    if day > now.date() + timedelta(days=MAX_DAYS_AHEAD):
        return f"Appointments can only be booked up to {MAX_DAYS_AHEAD} days ahead.", None, None
    return None, day, start


# ---- 8. Payments ------------------------------------------------------------------

def payment_amount(value, due=None):
    error = required(value, "Amount paid")
    if error:
        return error
    amount = _decimal(value)
    if amount is None:
        return "Amount paid must be a number."
    if amount < 0:
        return "Amount paid can't be negative."
    if amount > MAX_PAYMENT:
        return f"Amount paid can't be more than ₱{MAX_PAYMENT:,.2f}."
    if amount != amount.quantize(Decimal("0.01")):
        return "Amount paid can have at most 2 decimal places."
    if due is not None and amount < Decimal(str(due)):
        return f"Amount paid is not enough. ₱{Decimal(str(due)) - amount:,.2f} is still due."
    return None


def payment_method(value):
    if not (value or "").strip():
        return "Please select a payment method."
    if value not in PAYMENT_METHODS:
        return "That payment method is not accepted."
    return None
