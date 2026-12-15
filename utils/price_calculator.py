"""Transparent, rule-based resale price estimation.

This is a plain depreciation formula (NOT a trained ML model). Every factor is
listed below and returned step-by-step so the user can see how the number was
produced. The result is an *illustrative estimate*, not a guaranteed market
selling price.

    resale = purchase_price
             x age_retention(age, category)
             x brand_factor            (from watch_brands table)
             x condition_factor
             x box_factor              (1.04 if original box is available)
             x invoice_factor          (1.03 if original invoice is available)

    age_retention:
        age <= 1 year : 1 - first_year_drop * age
        age  > 1 year : (1 - first_year_drop) * (1 - annual_decay) ** (age - 1)
        never below AGE_RETENTION_FLOOR (15 %)

The final value is capped at the original price and never below 5 % of it.
"""
from typing import Dict, List

CATEGORY_PROFILE: Dict[str, Dict[str, float]] = {
    "Analog":     {"first_year_drop": 0.20, "annual_decay": 0.12},
    "Digital":    {"first_year_drop": 0.22, "annual_decay": 0.15},
    "Smartwatch": {"first_year_drop": 0.30, "annual_decay": 0.25},
    "Automatic":  {"first_year_drop": 0.18, "annual_decay": 0.09},
}
CONDITION_FACTOR: Dict[str, float] = {"Excellent": 1.00, "Good": 0.88, "Fair": 0.72, "Poor": 0.50}
BOX_FACTOR = 1.04
INVOICE_FACTOR = 1.03
AGE_RETENTION_FLOOR = 0.15
MIN_RESALE_RATIO = 0.05


def age_retention(age_years: float, category: str) -> float:
    profile = CATEGORY_PROFILE[category]
    drop, decay = profile["first_year_drop"], profile["annual_decay"]
    if age_years <= 1:
        value = 1 - drop * age_years
    else:
        value = (1 - drop) * (1 - decay) ** (age_years - 1)
    return max(value, AGE_RETENTION_FLOOR)


def calculate_estimate(
    purchase_price: float,
    age_years: float,
    brand_factor: float,
    category: str,
    condition: str,
    has_box: bool,
    has_invoice: bool,
) -> dict:
    if purchase_price is None or purchase_price <= 0:
        raise ValueError("Purchase price must be greater than zero.")
    if age_years < 0:
        raise ValueError("Watch age cannot be negative.")
    if category not in CATEGORY_PROFILE:
        raise ValueError(f"Unknown category: {category}")
    if condition not in CONDITION_FACTOR:
        raise ValueError(f"Unknown condition: {condition}")
    if not 0.5 <= brand_factor <= 1.5:
        raise ValueError("Brand factor must be between 0.50 and 1.50.")

    retention = age_retention(age_years, category)
    cond = CONDITION_FACTOR[condition]
    box = BOX_FACTOR if has_box else 1.0
    inv = INVOICE_FACTOR if has_invoice else 1.0

    running = float(purchase_price)
    steps: List[dict] = [{"Step": "Original purchase price", "Factor": "-", "Value": running}]
    for label, factor in [
        (f"Age & {category.lower()} depreciation ({age_years:.2f} yrs)", retention),
        ("Brand factor", brand_factor),
        (f"Condition: {condition}", cond),
        ("Original box" + ("" if has_box else " (not available)"), box),
        ("Original invoice" + ("" if has_invoice else " (not available)"), inv),
    ]:
        running *= factor
        steps.append({"Step": label, "Factor": f"x {factor:.3f}", "Value": running})

    estimated = min(max(running, purchase_price * MIN_RESALE_RATIO), float(purchase_price))
    if estimated != running:
        steps.append({"Step": "Safety limits (5 % floor, original price cap)", "Factor": "-", "Value": estimated})
    estimated = round(estimated, 2)

    return {
        "age_retention": retention,
        "brand_factor": brand_factor,
        "condition_factor": cond,
        "box_factor": box,
        "invoice_factor": inv,
        "estimated_price": estimated,
        "depreciation_pct": round((1 - estimated / float(purchase_price)) * 100, 2),
        "value_difference": round(float(purchase_price) - estimated, 2),
        "steps": steps,
    }
