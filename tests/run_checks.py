"""End-to-end checks for WATCHVALUE. Run:  python tests/run_checks.py
Needs a running MySQL server configured in config.py / WV_DB_* variables.
Creates and removes only its own test records (source_note = 'AUTOTEST')."""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from streamlit.testing.v1 import AppTest  # noqa: E402

import database as db  # noqa: E402
from utils.date_calculator import calculate_age, validate_purchase_date  # noqa: E402
from utils.price_calculator import calculate_estimate  # noqa: E402
from utils.ui import fmt_inr  # noqa: E402

PASSED = []


def check(name, cond, extra=""):
    PASSED.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra else ""))


def goto(at, page):
    at.button(key=f"nav_{page}").click().run()
    assert not at.exception, [e.value for e in at.exception]


# ---- 1. imports / connection ------------------------------------------------
check("MySQL connection", db.check_connection())
db.init_database()
check("Tables created + seeded", len(db.list_brands(False)) >= 7 and db.get_stats("REFERENCE")["total"] >= 10)

# ---- 2. date calculation ----------------------------------------------------
t = date(2026, 12, 13)
a = calculate_age(date(2024, 12, 13), t)
check("Age exactly 2 years", (a["years"], a["months"], a["days"]) == (2, 0, 0), a["label"])
a = calculate_age(date(2025, 1, 31), t)
check("Age 1 year 10 months 12 days", (a["years"], a["months"], a["days"]) == (1, 10, 12), a["label"])
check("Future date rejected", not validate_purchase_date(date.today() + timedelta(days=1))[0])
check("Today accepted, age 0 days", calculate_age(date.today())["total_days"] == 0)
check("Uses system date", calculate_age(date.today() - timedelta(days=400))["total_days"] == 400)

# ---- 3. price estimation ----------------------------------------------------
r = calculate_estimate(10000, 2.0, 1.0, "Analog", "Good", True, True)
exp = 10000 * (0.8 * 0.88) * 1.0 * 0.88 * 1.04 * 1.03
check("Formula matches hand calculation", abs(r["estimated_price"] - round(exp, 2)) < 0.01, f"{r['estimated_price']}")
check("Value difference + depreciation consistent",
      abs(r["value_difference"] - (10000 - r["estimated_price"])) < 0.01 and 0 < r["depreciation_pct"] < 100)
worse = calculate_estimate(10000, 2.0, 1.0, "Analog", "Poor", False, False)["estimated_price"]
check("Worse condition/no papers lowers value", worse < r["estimated_price"])
check("Older watch is worth less", calculate_estimate(10000, 6, 1, "Digital", "Good", False, False)["estimated_price"]
      < calculate_estimate(10000, 1, 1, "Digital", "Good", False, False)["estimated_price"])
check("Estimate never exceeds original", calculate_estimate(10000, 0, 1.5, "Automatic", "Excellent", True, True)["estimated_price"] <= 10000)
for bad in [(0, 1), (-5, 1), (1000, -1)]:
    try:
        calculate_estimate(bad[0], bad[1], 1.0, "Analog", "Good", True, True)
        check(f"Invalid input rejected {bad}", False)
    except ValueError:
        check(f"Invalid input rejected {bad}", True)
check("INR formatting", fmt_inr(1234567) == "₹12,34,567")

# ---- 4. CRUD ----------------------------------------------------------------
brand = db.list_brands()[0]
rec = dict(brand_id=brand["id"], model_name="AUTOTEST Model", category="Analog", condition="Good",
           purchase_price=5000, purchase_date=date.today() - timedelta(days=365), age_days=365, age_years=1.0,
           has_box=True, has_invoice=False, depreciation_pct=30.0, estimated_price=3500, value_difference=1500,
           record_source="USER", source_note="AUTOTEST")
rid = db.insert_estimation(rec)
got = db.get_estimation(rid)
check("INSERT + READ", got and got["model_name"] == "AUTOTEST Model" and float(got["estimated_price"]) == 3500)
db.update_estimation(rid, {"estimated_price": 3300, "condition_grade": "Fair"})
got = db.get_estimation(rid)
check("UPDATE", float(got["estimated_price"]) == 3300 and got["condition"] == "Fair")
check("Search/filter/sort", any(r["id"] == rid for r in db.fetch_estimations("AUTOTEST", "Fair", source="USER", sort="Estimated price: Low to High")))
try:
    db.insert_estimation(dict(rec, purchase_price=-1))
    check("DB constraint rejects negative price", False)
except Exception:
    check("DB constraint rejects negative price", True)
check("SQL injection treated as text", db.fetch_estimations("x' OR '1'='1") == [])
before = db.get_stats()["total"]
db.delete_estimation(rid)
check("DELETE + stats update", db.get_estimation(rid) is None and db.get_stats()["total"] == before - 1)
check("Admin auth", db.authenticate("admin", "admin123") and not db.authenticate("admin", "wrong"))

# ---- 5. UI end-to-end -------------------------------------------------------
at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=90).run()
check("Dashboard renders", not at.exception and any("Know Your Watch" in m.value for m in at.markdown))
n0 = db.get_stats()["total"]
at.button(key="hero_cta").click().run()
check("Hero button opens estimator", at.session_state["page"] == "Estimate Watch")

form_btn = lambda: [b for b in at.button if b.label.startswith("Calculate")][0]
# invalid: empty model, zero price
form_btn().click().run()
check("Empty form rejected, nothing saved", len(at.error) >= 2 and db.get_stats()["total"] == n0, f"{len(at.error)} errors")

at.text_input[1].set_value("AUTOTEST Raga")  # index 0 = global search
at.number_input[0].set_value(10000.0)
at.date_input[0].set_value(date.today() - timedelta(days=730))
at.selectbox(key=None) if False else None
form_btn().click().run()
check("Valid estimate saved to MySQL", db.get_stats()["total"] == n0 + 1 and any("saved to MySQL" in s.value for s in at.success))
row = db.fetch_estimations("AUTOTEST", source="USER")[0]
check("Saved age matches purchase date", row["age_days"] == 730, f"age_days={row['age_days']}")

for page in ["History", "Compare", "Analytics"]:
    goto(at, page)
    check(f"{page} page renders", not at.exception and not at.error)

goto(at, "History")
at.text_input(key="hist_search").set_value("AUTOTEST").run()
check("History search by model", "1 record(s) found" in " ".join(c.value for c in at.caption))
at.selectbox(key="hist_cond").set_value("Excellent").run()
check("History condition filter", "0 record(s)" in " ".join(c.value for c in at.caption) or len(at.info) > 0)
at.selectbox(key="hist_cond").set_value("All").run()

goto(at, "Compare")
at.selectbox(key="cmp_a").select_index(0)
at.selectbox(key="cmp_b").select_index(1).run()
check("Comparison shows two records", not at.exception and any("holds its value better" in s.value or "retain" in s.value for s in at.success))

goto(at, "Admin")
at.text_input[1].set_value("admin")
at.text_input[2].set_value("bad")
[b for b in at.button if b.label == "Sign in"][0].click().run()
check("Admin wrong password rejected", any("Invalid" in e.value for e in at.error))
at.text_input[2].set_value("admin123")
[b for b in at.button if b.label == "Sign in"][0].click().run()
check("Admin login works", "admin" in at.session_state and any("Signed in" in s.value for s in at.success))
check("Admin tabs render", len(at.tabs) == 4 and not at.exception)

# admin: add + delete brand, delete test record
at.text_input(key=None) if False else None
db.add_brand("AUTOTESTBRAND", "Value", 0.9)
check("Brand add", any(b["name"] == "AUTOTESTBRAND" for b in db.list_brands()))
bid = [b for b in db.list_brands() if b["name"] == "AUTOTESTBRAND"][0]["id"]
db.update_brand(bid, "Premium", 1.1, False)
check("Brand update + deactivate", all(b["name"] != "AUTOTESTBRAND" for b in db.list_brands()))
db.delete_brand(bid)
check("Brand delete", all(b["name"] != "AUTOTESTBRAND" for b in db.list_brands(False)))
db.delete_estimations([r["id"] for r in db.fetch_estimations("AUTOTEST")])
check("Cleanup + dashboard auto-updates", db.get_stats()["total"] == n0)

print(f"\n{sum(PASSED)}/{len(PASSED)} checks passed")
sys.exit(0 if all(PASSED) else 1)
