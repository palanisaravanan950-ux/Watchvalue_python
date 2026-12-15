"""Watch age calculation. Always uses the current system date (date.today())."""
from datetime import date, timedelta
from typing import Optional, Tuple

from config import EARLIEST_PURCHASE_DATE


def validate_purchase_date(purchase_date, today: Optional[date] = None) -> Tuple[bool, str]:
    today = today or date.today()
    if purchase_date is None:
        return False, "Please select the purchase date."
    if not isinstance(purchase_date, date):
        return False, "Purchase date is not a valid date."
    if purchase_date > today:
        return False, "Purchase date cannot be in the future."
    if purchase_date < date.fromisoformat(EARLIEST_PURCHASE_DATE):
        return False, f"Purchase date cannot be earlier than {EARLIEST_PURCHASE_DATE}."
    return True, ""


def calculate_age(purchase_date: date, today: Optional[date] = None) -> dict:
    """Return the age of a watch as years/months/days plus total days and decimal years."""
    today = today or date.today()
    ok, msg = validate_purchase_date(purchase_date, today)
    if not ok:
        raise ValueError(msg)

    years = today.year - purchase_date.year
    months = today.month - purchase_date.month
    days = today.day - purchase_date.day
    if days < 0:
        months -= 1
        days += (today.replace(day=1) - timedelta(days=1)).day  # days in previous month
    if months < 0:
        years -= 1
        months += 12

    total_days = (today - purchase_date).days
    return {
        "years": years,
        "months": months,
        "days": days,
        "total_days": total_days,
        "decimal_years": total_days / 365.25,
        "label": format_age(years, months, days),
    }


def format_age(years: int, months: int, days: int) -> str:
    parts = []
    if years:
        parts.append(f"{years} year{'s' if years != 1 else ''}")
    if months:
        parts.append(f"{months} month{'s' if months != 1 else ''}")
    if days or not parts:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    return ", ".join(parts)
