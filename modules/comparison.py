"""Watch Price Comparison: two saved records side by side."""
import plotly.graph_objects as go
import streamlit as st

import database as db
from utils import ui
from utils.date_calculator import calculate_age


def _label(r: dict) -> str:
    return f"#{r['id']}  {r['brand']} {r['model_name']}  ({ui.fmt_inr(r['estimated_price'])})"


def render() -> None:
    ui.page_header("Watch Price Comparison", "Pick any two saved estimations to compare them side by side.")
    rows = db.fetch_estimations()
    if len(rows) < 2:
        st.info("You need at least two saved estimations to compare. Add more from **Estimate Watch**.")
        return
    by_label = {_label(r): r for r in rows}
    labels = list(by_label)
    c1, c2 = st.columns(2)
    a_label = c1.selectbox("First watch", labels, index=0, key="cmp_a")
    b_label = c2.selectbox("Second watch", labels, index=1, key="cmp_b")
    if a_label == b_label:
        st.warning("Choose two different records to compare.")
        return
    a, b = db.get_estimation(by_label[a_label]["id"]), db.get_estimation(by_label[b_label]["id"])
    if a is None or b is None:
        st.error("One of the selected records no longer exists.")
        return

    names = [f"{a['brand']} {a['model_name']}", f"{b['brand']} {b['model_name']}"]
    ages = [calculate_age(a["purchase_date"]), calculate_age(b["purchase_date"])]
    cols = st.columns(2)
    for col, rec, age, name in zip(cols, (a, b), ages, names):
        with col.container(border=True):
            pill = "pill-ref" if rec["record_source"] == "REFERENCE" else "pill-user"
            st.markdown(f"#### {ui.esc(name)} <span class='pill {pill}'>{ui.badge(rec['record_source'])}</span>", unsafe_allow_html=True)
            rows_ = [("Brand and model", name), ("Original purchase price", ui.fmt_inr(rec["purchase_price"])),
                     ("Purchase date", rec["purchase_date"].strftime("%d %b %Y")), ("Calculated age", age["label"]),
                     ("Condition", rec["condition"]), ("Estimated resale value", ui.fmt_inr(rec["estimated_price"])),
                     ("Value retained", f"{100 - float(rec['depreciation_pct']):.1f}%")]
            st.markdown("".join(f'<div class="detail-row"><span>{ui.esc(x)}</span><span><b>{ui.esc(y)}</b></span></div>'
                                for x, y in rows_), unsafe_allow_html=True)

    with st.container(border=True):
        fig = go.Figure()
        fig.add_bar(name="Original price", x=names, y=[float(a["purchase_price"]), float(b["purchase_price"])],
                    marker_color="#0A1A3C", text=[ui.fmt_inr(a["purchase_price"]), ui.fmt_inr(b["purchase_price"])],
                    textposition="outside")
        fig.add_bar(name="Estimated resale", x=names, y=[float(a["estimated_price"]), float(b["estimated_price"])],
                    marker_color="#22D3EE", text=[ui.fmt_inr(a["estimated_price"]), ui.fmt_inr(b["estimated_price"])],
                    textposition="outside")
        fig.update_layout(barmode="group", title="Original vs estimated resale price", yaxis_title="Price (₹)")
        st.plotly_chart(ui.style_fig(fig, 400), width="stretch")

    ret_a, ret_b = 100 - float(a["depreciation_pct"]), 100 - float(b["depreciation_pct"])
    if abs(ret_a - ret_b) < 0.05:
        st.success("Both watches retain about the same share of their original value.")
    else:
        better, diff = (names[0], ret_a - ret_b) if ret_a > ret_b else (names[1], ret_b - ret_a)
        st.success(f"{better} holds its value better, retaining {diff:.1f} percentage points more of its original price.")
    ui.disclaimer()
