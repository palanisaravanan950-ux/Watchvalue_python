"""Estimate Watch Price page: validated form -> formula -> MySQL -> result view."""
import uuid
from datetime import date
from io import BytesIO

import plotly.graph_objects as go
import streamlit as st
from PIL import Image

import database as db
from config import (ALLOWED_IMAGE_TYPES, CATEGORIES, CONDITIONS, EARLIEST_PURCHASE_DATE,
                    MAX_PRICE, MAX_UPLOAD_MB, MIN_PRICE, UPLOAD_DIR)
from utils import ui
from utils.common import goto, to_df
from utils.date_calculator import calculate_age, validate_purchase_date
from utils.price_calculator import calculate_estimate


def _save_image(uploaded):
    """Validate that the upload is a real image, store it, return its relative path."""
    data = uploaded.getvalue()
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(f"Image is larger than {MAX_UPLOAD_MB} MB.")
    try:
        Image.open(BytesIO(data)).verify()
    except Exception as exc:  # noqa: BLE001 - any decoder failure means "not an image"
        raise ValueError("The uploaded file is not a valid image.") from exc
    ext = uploaded.name.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_IMAGE_TYPES:
        raise ValueError("Unsupported image type.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return f"assets/watch_images/{name}"


def _validate(model, price, purchase_date):
    errors = []
    if not model or len(model.strip()) < 2:
        errors.append("Enter the watch model (at least 2 characters).")
    if price is None or price < MIN_PRICE:
        errors.append(f"Original purchase price must be at least {ui.fmt_inr(MIN_PRICE)}.")
    elif price > MAX_PRICE:
        errors.append(f"Original purchase price cannot exceed {ui.fmt_inr(MAX_PRICE)}.")
    ok, msg = validate_purchase_date(purchase_date)
    if not ok:
        errors.append(msg)
    return errors


def render() -> None:
    ui.page_header("Estimate Watch Price", "Tell us about your watch. The age is calculated automatically from the purchase date.")
    brands = {b["name"]: b for b in db.list_brands()}
    if not brands:
        st.error("No active watch brands are available. An admin must enable at least one brand.")
        return

    left, right = st.columns([1.5, 1], gap="large")
    with left:
        with st.form("estimate_form", clear_on_submit=False):
            c1, c2 = st.columns(2)
            brand_name = c1.selectbox("Watch brand", list(brands))
            model = c2.text_input("Watch model", max_chars=120, placeholder="e.g. Karishma 2758YM01")
            price = c1.number_input("Original purchase price (₹)", min_value=0.0, max_value=float(MAX_PRICE),
                                    value=0.0, step=100.0, format="%.2f")
            today = date.today()
            purchase_date = c2.date_input("Purchase date", value=today, min_value=date.fromisoformat(EARLIEST_PURCHASE_DATE),
                                          max_value=today, help="Future dates are not allowed.")
            category = c1.selectbox("Watch category", CATEGORIES)
            condition = c2.selectbox("Watch condition", CONDITIONS, index=1,
                                     help="Excellent: like new. Good: light wear. Fair: visible scratches. Poor: heavy wear or faults.")
            box = c1.radio("Box availability", ["Yes", "No"], index=1, horizontal=True)
            invoice = c2.radio("Original invoice availability", ["Yes", "No"], index=1, horizontal=True)
            upload = st.file_uploader("Watch image (optional)", type=ALLOWED_IMAGE_TYPES,
                                      help=f"PNG, JPG or WEBP up to {MAX_UPLOAD_MB} MB.")
            submitted = st.form_submit_button("Calculate resale estimate", type="primary")

        if submitted:
            errors = _validate(model, price, purchase_date)
            if errors:
                for e in errors:
                    st.error(e)
            else:
                image_path = None
                try:
                    if upload is not None:
                        image_path = _save_image(upload)
                    age = calculate_age(purchase_date)
                    brand = brands[brand_name]
                    res = calculate_estimate(price, age["decimal_years"], float(brand["brand_factor"]),
                                             category, condition, box == "Yes", invoice == "Yes")
                    record = {
                        "brand_id": brand["id"], "model_name": model.strip(), "category": category,
                        "condition": condition, "purchase_price": price, "purchase_date": purchase_date,
                        "age_days": age["total_days"], "age_years": round(age["decimal_years"], 2),
                        "has_box": box == "Yes", "has_invoice": invoice == "Yes",
                        "depreciation_pct": res["depreciation_pct"], "estimated_price": res["estimated_price"],
                        "value_difference": res["value_difference"], "image_path": image_path,
                        "record_source": "USER", "source_note": "Entered by user",
                        "user_id": (st.session_state.get("admin") or {}).get("id"),
                    }
                    record_id = db.insert_estimation(record)
                    st.session_state["last_estimate"] = {
                        "id": record_id, "brand": brand_name, "model": model.strip(), "price": price,
                        "age": age, "res": res, "image_path": image_path}
                except Exception as exc:  # noqa: BLE001
                    if image_path:
                        (UPLOAD_DIR / image_path.rsplit("/", 1)[-1]).unlink(missing_ok=True)
                    st.error(f"Could not complete the estimate: {exc}")

    with right:
        st.markdown(f'<div style="text-align:center;padding:.5rem 0">{ui.watch_svg(250, animate=False)}</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="section-title">How the estimate works</div>', unsafe_allow_html=True)
            st.markdown("Price x age depreciation x brand x condition x box x invoice. "
                        "Every factor is shown after you calculate.")
        with st.expander("Need a price reference? See real model list prices"):
            ref = to_df(db.fetch_estimations(search=brand_name, source="REFERENCE"))
            ref = ref[ref["brand"] == brand_name] if not ref.empty else ref
            if ref.empty:
                st.caption("No reference models saved for this brand yet.")
            else:
                st.dataframe(ref[["model_name", "purchase_price"]].rename(columns={"model_name": "Model", "purchase_price": "List price"}),
                             hide_index=True, width="stretch",
                             column_config={"List price": st.column_config.NumberColumn(format="₹%d")})

    if "last_estimate" in st.session_state:
        _render_result(st.session_state["last_estimate"])


def _render_result(r: dict) -> None:
    res, age = r["res"], r["age"]
    st.divider()
    st.success(f"Estimate saved to MySQL as record #{r['id']}.")
    st.markdown(f"### {ui.esc(r['brand'])} {ui.esc(r['model'])}")
    cols = st.columns(5)
    items = [
        ("Original purchase price", ui.fmt_inr(r["price"]), "what you paid", "wallet"),
        ("Calculated watch age", age["label"], f"{age['total_days']} days since purchase", "watch"),
        ("Depreciation", f"{res['depreciation_pct']:.1f}%", "total value lost", "trend"),
        ("Estimated resale price", ui.fmt_inr(res["estimated_price"]), "illustrative estimate", "crown"),
        ("Value difference", ui.fmt_inr(res["value_difference"]), "original minus estimate", "tag"),
    ]
    for col, (a, b, c, d) in zip(cols, items):
        col.markdown(ui.kpi_card(a, b, c, d), unsafe_allow_html=True)
    ui.disclaimer()

    g1, g2 = st.columns([1.1, 1], gap="large")
    with g1.container(border=True):
        fig = go.Figure(go.Bar(x=["Original price", "Estimated resale"], y=[r["price"], res["estimated_price"]],
                               marker_color=["#0A1A3C", "#22D3EE"], width=0.5,
                               text=[ui.fmt_inr(r["price"]), ui.fmt_inr(res["estimated_price"])], textposition="outside"))
        fig.update_layout(title="Original price vs estimated resale price", yaxis_title="Price (₹)", showlegend=False)
        st.plotly_chart(ui.style_fig(fig, 380), width="stretch")
    with g2.container(border=True):
        st.markdown('<div class="section-title">Formula breakdown</div>', unsafe_allow_html=True)
        steps = [{"Step": s["Step"], "Factor": s["Factor"], "Running value": s["Value"]} for s in res["steps"]]
        st.dataframe(steps, hide_index=True, width="stretch",
                     column_config={"Running value": st.column_config.NumberColumn(format="₹%d")})
        if r.get("image_path"):
            from config import BASE_DIR
            st.image(str(BASE_DIR / r["image_path"]), caption="Uploaded watch image", width=220)

    b1, b2, _ = st.columns([1, 1, 3])
    b1.button("View in history", on_click=goto, args=("History",), key="res_hist")
    if b2.button("Estimate another", key="res_new"):
        st.session_state.pop("last_estimate", None)
        st.rerun()
