"""Home / Dashboard page."""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

import database as db
from utils import ui
from utils.common import goto, source_filter, to_df


def _last_months(n: int = 6):
    y, m, out = date.today().year, date.today().month, []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out[::-1]


def render() -> None:
    with st.container(key="hero"):
        left, right = st.columns([1.2, 1], vertical_alignment="center")
        with left:
            st.markdown('<span class="hero-chip">Smart resale insights</span>'
                        '<div class="hero-title">Know Your Watch\'s Realistic Resale Value</div>'
                        '<div class="hero-sub">Smart insights to estimate your watch\'s resale worth.</div>',
                        unsafe_allow_html=True)
            st.button("Estimate My Watch", type="primary", key="hero_cta", on_click=goto, args=("Estimate Watch",))
            st.markdown('<div class="hero-note">Estimates come from a transparent depreciation formula, not a guaranteed market price.</div>',
                        unsafe_allow_html=True)
        with right:
            st.markdown(f'<div style="text-align:center">{ui.watch_svg(330)}</div>', unsafe_allow_html=True)

    st.write("")
    source = source_filter("dash_source")
    stats = db.get_stats(source)

    k = st.columns(4)
    cards = [
        ("Total watches evaluated", f"{int(stats['total'])}", "records in MySQL", "watch"),
        ("Average estimated resale", ui.fmt_inr(stats["avg_est"]), f"avg depreciation {stats['avg_dep']:.1f}%", "trend"),
        ("Highest estimated resale", ui.fmt_inr(stats["max_est"]), stats["top_watch"], "crown"),
        ("Total original purchase value", ui.fmt_inr(stats["total_original"]),
         f"now worth about {ui.fmt_inr(stats['total_estimated'])}", "wallet"),
    ]
    for col, (label, value, sub, ic) in zip(k, cards):
        col.markdown(ui.kpi_card(label, value, sub, ic), unsafe_allow_html=True)

    if stats["total"] == 0:
        st.info("No estimations yet. Use **Estimate My Watch** to add your first one.")
        return

    st.write("")
    c1, c2 = st.columns([1.55, 1])
    with c1.container(border=True):
        st.markdown('<div class="section-title">Recent price estimations</div>', unsafe_allow_html=True)
        df = to_df(db.fetch_estimations(source=source, limit=8))
        view = df[["brand", "model_name", "condition", "purchase_price", "estimated_price", "Source"]].rename(columns={
            "brand": "Brand", "model_name": "Model", "condition": "Condition",
            "purchase_price": "Original", "estimated_price": "Estimated resale"})
        st.dataframe(view, hide_index=True, width="stretch", column_config={
            "Original": st.column_config.NumberColumn(format="₹%d"),
            "Estimated resale": st.column_config.NumberColumn(format="₹%d")})

    brands = pd.DataFrame(db.brand_stats(source))
    brands[["avg_est", "avg_orig", "avg_dep"]] = brands[["avg_est", "avg_orig", "avg_dep"]].astype(float)
    with c2.container(border=True):
        fig = px.pie(brands, names="grp", values="n", hole=0.62, title="Watches evaluated by brand")
        fig.update_traces(textinfo="label+value", marker=dict(line=dict(color="white", width=2)))
        fig.update_layout(showlegend=False)
        st.plotly_chart(ui.style_fig(fig, 330), width="stretch")

    d1, d2 = st.columns(2)
    with d1.container(border=True):
        fig = px.bar(brands.sort_values("avg_est"), x="avg_est", y="grp", orientation="h",
                     text=brands.sort_values("avg_est")["avg_est"].map(ui.fmt_inr),
                     title="Average estimated resale value by brand",
                     labels={"avg_est": "Average estimated price (₹)", "grp": ""})
        fig.update_traces(marker_color="#1E6BFF", textposition="outside", cliponaxis=False)
        st.plotly_chart(ui.style_fig(fig), width="stretch")
    with d2.container(border=True):
        m = pd.DataFrame(db.monthly_activity(source))
        months = pd.DataFrame({"month": _last_months()})
        if not m.empty:
            m["n"] = m["n"].astype(int)
            months = months.merge(m[["month", "n"]], on="month", how="left")
        months["n"] = months.get("n", 0)
        months["n"] = months["n"].fillna(0).astype(int)
        fig = px.bar(months, x="month", y="n", text="n", title="Monthly estimation activity",
                     labels={"month": "Month", "n": "Estimations"})
        fig.update_traces(marker_color="#22D3EE", textposition="outside", cliponaxis=False)
        st.plotly_chart(ui.style_fig(fig), width="stretch")
