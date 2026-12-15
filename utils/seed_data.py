"""Reference records: real watch models with retail prices found on public Indian
retail listings (Flipkart / Titan / Fossil / dealer pages, searched Dec 2026).

IMPORTANT - what is real and what is illustrative:
  * model names and list prices are taken from the sources noted per record;
  * the age and condition of each reference watch are ASSUMED for demonstration;
  * the estimated value is computed by this app's own formula.
All of them are stored with record_source = 'REFERENCE' and shown with a
"Reference" badge so they are never confused with user-entered estimations.
"""
from datetime import date, timedelta

import database as db
from utils.date_calculator import calculate_age
from utils.price_calculator import calculate_estimate

# brand, model, category, list price (INR), assumed age (days), condition, box, invoice, source
REFERENCE_WATCHES = [
    ("Titan", "Karishma 2758YM01", "Analog", 4045, 420, "Good", True, True, "kamalwatch.com listing"),
    ("Titan", "Karishma 2760NM01", "Analog", 3795, 900, "Fair", False, True, "kamalwatch.com listing"),
    ("Titan", "Raga 311WM05", "Analog", 10925, 250, "Excellent", True, True, "kamalwatch.com listing"),
    ("Casio", "G-Shock GA-2100-1A1", "Digital", 9195, 700, "Good", True, False, "Flipkart MRP"),
    ("Casio", "G-Shock GA-B2100-1A1", "Digital", 11995, 180, "Excellent", True, True, "kamalwatch.com listing"),
    ("Casio", "G-Shock GBM-2100A-1A2DR", "Digital", 19995, 1100, "Fair", False, False, "Flipkart MRP"),
    ("Seiko", "Seiko 5 SNK807", "Automatic", 15900, 1500, "Good", True, True, "bajajfinserv.in price list"),
    ("Seiko", "Seiko 5 Sports SRPD51K1", "Automatic", 30000, 800, "Excellent", True, True, "bajajfinserv.in price list"),
    ("Seiko", "Presage SRPB41J1", "Automatic", 47000, 2000, "Good", True, True, "bajajfinserv.in price list"),
    ("Fossil", "Grant FS4735", "Analog", 12995, 1300, "Good", False, True, "Flipkart MRP"),
    ("Fossil", "Grant FS4835", "Analog", 12495, 365, "Excellent", True, True, "fossil.com/en-in"),
    ("Timex", "Weekender TW2R42500", "Analog", 6900, 600, "Fair", False, False,
     "approx. - US list price $81 converted at INR 85/USD"),
    ("Citizen", "Eco-Drive BM8180-03E", "Analog", 11500, 1000, "Good", True, False,
     "approx. - US price ~$135 converted at INR 85/USD"),
]


def seed_reference_data() -> int:
    """Insert reference records once (idempotent). Returns number of rows inserted."""
    if db.query("SELECT id FROM watch_estimations WHERE record_source = 'REFERENCE' LIMIT 1"):
        return 0
    brands = {b["name"]: b for b in db.list_brands(active_only=False)}
    today = date.today()
    inserted = 0
    for brand, model, cat, price, age_days, cond, box, inv, src in REFERENCE_WATCHES:
        if brand not in brands:
            continue
        purchase_date = today - timedelta(days=age_days)
        age = calculate_age(purchase_date, today)
        res = calculate_estimate(price, age["decimal_years"], float(brands[brand]["brand_factor"]),
                                 cat, cond, box, inv)
        db.insert_estimation({
            "brand_id": brands[brand]["id"], "model_name": model, "category": cat, "condition": cond,
            "purchase_price": price, "purchase_date": purchase_date, "age_days": age["total_days"],
            "age_years": round(age["decimal_years"], 2), "has_box": box, "has_invoice": inv,
            "depreciation_pct": res["depreciation_pct"], "estimated_price": res["estimated_price"],
            "value_difference": res["value_difference"], "record_source": "REFERENCE",
            "source_note": f"List price: {src}. Age/condition assumed for demo.",
        })
        inserted += 1
    return inserted
