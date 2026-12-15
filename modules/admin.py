"""Admin dashboard: login, records, brands, statistics, account."""
from datetime import date

import pymysql
import streamlit as st

import database as db
from config import BASE_DIR, CATEGORIES, CONDITIONS, EARLIEST_PURCHASE_DATE, MAX_PRICE, MIN_PRICE
from utils import ui
from utils.common import to_df
from utils.date_calculator import calculate_age, validate_purchase_date
from utils.price_calculator import calculate_estimate

TIERS = ["Premium", "Mid-range", "Value"]


def render() -> None:
    ui.page_header("Admin Dashboard", "Manage records, supported brands and application statistics.")
    admin = st.session_state.get("admin")
    if not admin:
        _login()
        return
    top = st.columns([4, 1])
    top[0].success(f"Signed in as {admin['username']}")
    if top[1].button("Log out", key="admin_logout"):
        st.session_state.pop("admin", None)
        st.rerun()
    t1, t2, t3, t4 = st.tabs(["Records", "Brands", "Statistics", "Account"])
    with t1:
        _records()
    with t2:
        _brands()
    with t3:
        _statistics()
    with t4:
        _account(admin)


def _login() -> None:
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        with st.form("admin_login"):
            st.markdown("#### Admin sign in")
            user = st.text_input("Username")
            pw = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", type="primary"):
                found = db.authenticate(user.strip(), pw) if user and pw else None
                if found and found["role"] == "admin":
                    st.session_state["admin"] = {"id": found["id"], "username": found["username"]}
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
        st.caption("First run default: admin / admin123. Change it under Account after signing in.")


def _records() -> None:
    rows = db.fetch_estimations()
    st.caption(f"{len(rows)} record(s) in watch_estimations")
    if not rows:
        st.info("No records.")
        return
    df = to_df(rows)
    view = df[["id", "brand", "model_name", "condition", "purchase_price", "estimated_price", "Source", "created_at"]].rename(
        columns={"id": "ID", "brand": "Brand", "model_name": "Model", "condition": "Condition",
                 "purchase_price": "Original", "estimated_price": "Estimated", "created_at": "Created"})
    ev = st.dataframe(view, hide_index=True, width="stretch", on_select="rerun", selection_mode="multi-row",
                      key="admin_tbl", column_config={"Original": st.column_config.NumberColumn(format="₹%d"),
                                                      "Estimated": st.column_config.NumberColumn(format="₹%d")})
    chosen = [int(df.iloc[i]["id"]) for i in ev.selection.rows]
    c1, c2 = st.columns([1, 3])
    confirm = c2.checkbox(f"I understand that deleting {len(chosen)} selected record(s) is permanent", key="admin_del_ok",
                          disabled=not chosen)
    if c1.button("Delete selected", type="primary", disabled=not (chosen and confirm), key="admin_del"):
        for rec in df[df["id"].isin(chosen)].to_dict("records"):
            if rec.get("image_path"):
                (BASE_DIR / rec["image_path"]).unlink(missing_ok=True)
        n = db.delete_estimations(chosen)
        st.session_state.pop("admin_tbl", None)
        st.session_state["admin_del_ok"] = False
        st.toast(f"Deleted {n} record(s).")
        st.rerun()

    with st.expander("Correct an incorrect record (recalculates the estimate)"):
        labels = {f"#{r['id']}  {r['brand']} {r['model_name']}": r["id"] for r in rows}
        pick = st.selectbox("Record", list(labels), key="admin_edit_pick")
        rec = db.get_estimation(labels[pick])
        brands = {b["name"]: b for b in db.list_brands(active_only=False)}
        with st.form(f"admin_edit_{rec['id']}"):
            c1, c2 = st.columns(2)
            model = c1.text_input("Model", value=rec["model_name"])
            brand = c2.selectbox("Brand", list(brands), index=list(brands).index(rec["brand"]))
            price = c1.number_input("Original price (₹)", min_value=0.0, max_value=float(MAX_PRICE),
                                    value=float(rec["purchase_price"]), step=100.0)
            pdate = c2.date_input("Purchase date", value=rec["purchase_date"],
                                  min_value=date.fromisoformat(EARLIEST_PURCHASE_DATE), max_value=date.today())
            cat = c1.selectbox("Category", CATEGORIES, index=CATEGORIES.index(rec["category"]))
            cond = c2.selectbox("Condition", CONDITIONS, index=CONDITIONS.index(rec["condition"]))
            box = c1.checkbox("Original box", value=bool(rec["has_box"]))
            inv = c2.checkbox("Original invoice", value=bool(rec["has_invoice"]))
            if st.form_submit_button("Save correction", type="primary"):
                ok, msg = validate_purchase_date(pdate)
                if len(model.strip()) < 2:
                    st.error("Model name is too short.")
                elif price < MIN_PRICE:
                    st.error(f"Price must be at least {ui.fmt_inr(MIN_PRICE)}.")
                elif not ok:
                    st.error(msg)
                else:
                    age = calculate_age(pdate)
                    res = calculate_estimate(price, age["decimal_years"], float(brands[brand]["brand_factor"]), cat, cond, box, inv)
                    db.update_estimation(rec["id"], {
                        "model_name": model.strip(), "brand_id": brands[brand]["id"], "category": cat,
                        "condition_grade": cond, "purchase_price": price, "purchase_date": pdate,
                        "age_days": age["total_days"], "age_years": round(age["decimal_years"], 2),
                        "has_box": int(box), "has_invoice": int(inv), "depreciation_pct": res["depreciation_pct"],
                        "estimated_price": res["estimated_price"], "value_difference": res["value_difference"]})
                    st.success(f"Record #{rec['id']} updated. New estimate: {ui.fmt_inr(res['estimated_price'])}")


def _brands() -> None:
    brands = db.list_brands(active_only=False)
    st.dataframe([{"ID": b["id"], "Brand": b["name"], "Tier": b["tier"], "Brand factor": float(b["brand_factor"]),
                   "Active": bool(b["is_active"]), "Records": db.brand_usage(b["id"])} for b in brands],
                 hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        with st.form("add_brand", clear_on_submit=True):
            st.markdown("**Add a brand**")
            name = st.text_input("Brand name", max_chars=60)
            tier = st.selectbox("Tier", TIERS, index=1)
            factor = st.slider("Brand factor (resale multiplier)", 0.50, 1.50, 1.00, 0.01)
            if st.form_submit_button("Add brand", type="primary"):
                if len(name.strip()) < 2:
                    st.error("Enter a brand name.")
                else:
                    try:
                        db.add_brand(name, tier, factor)
                        st.success(f"{name.strip()} added.")
                        st.rerun()
                    except pymysql.err.IntegrityError:
                        st.error("That brand already exists.")
    with c2.container(border=True):
        st.markdown("**Edit or remove a brand**")
        by_name = {b["name"]: b for b in brands}
        sel = st.selectbox("Brand", list(by_name), key="brand_pick")
        b = by_name[sel]
        with st.form(f"edit_brand_{b['id']}"):
            tier = st.selectbox("Tier", TIERS, index=TIERS.index(b["tier"]))
            factor = st.slider("Brand factor", 0.50, 1.50, float(b["brand_factor"]), 0.01)
            active = st.checkbox("Active (shown in the estimate form)", value=bool(b["is_active"]))
            if st.form_submit_button("Save brand"):
                db.update_brand(b["id"], tier, factor, active)
                st.success("Brand updated.")
                st.rerun()
        used = db.brand_usage(b["id"])
        if st.button("Delete brand", key=f"delbrand_{b['id']}", disabled=used > 0,
                     help="Only brands without saved estimations can be deleted. Deactivate it instead."):
            db.delete_brand(b["id"])
            st.rerun()
        if used:
            st.caption(f"{used} record(s) use this brand, so it can only be deactivated.")


def _statistics() -> None:
    allr, user, ref = db.get_stats(), db.get_stats("USER"), db.get_stats("REFERENCE")
    c = st.columns(4)
    cards = [("All records", str(int(allr["total"])), "in watch_estimations", "watch"),
             ("Your estimations", str(int(user["total"])), "entered through the app", "tag"),
             ("Reference records", str(int(ref["total"])), "web-sourced list prices", "wallet"),
             ("Avg depreciation", f"{allr['avg_dep']:.1f}%", "all records", "trend")]
    for col, args in zip(c, cards):
        col.markdown(ui.kpi_card(*args), unsafe_allow_html=True)
    st.write("")
    c = st.columns(3)
    c[0].metric("Active brands", len(db.list_brands()))
    c[1].metric("Total original value", ui.fmt_inr(allr["total_original"]))
    c[2].metric("Total estimated value", ui.fmt_inr(allr["total_estimated"]))


def _account(admin: dict) -> None:
    with st.form("pw_form", clear_on_submit=True):
        st.markdown("**Change admin password**")
        cur = st.text_input("Current password", type="password")
        new = st.text_input("New password (min 8 characters)", type="password")
        rep = st.text_input("Repeat new password", type="password")
        if st.form_submit_button("Update password", type="primary"):
            if not db.authenticate(admin["username"], cur):
                st.error("Current password is incorrect.")
            elif len(new) < 8:
                st.error("New password must be at least 8 characters.")
            elif new != rep:
                st.error("Passwords do not match.")
            else:
                db.change_password(admin["id"], new)
                st.success("Password updated.")
