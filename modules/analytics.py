"""Analytics: interactive Plotly charts built from live MySQL records."""
import pandas as pd
import plotly.express as px
import streamlit as st

import database as db
from utils import ui
from utils.common import source_filter, to_df


def render() -> None:
    ui.page_header("Analytics", "Interactive charts calculated from your saved estimations.")
    source = source_filter("an_source")
    df = to_df(db.fetch_estimations(source=source))
    if df.empty:
        st.info("No records to analyse yet.")
        return
    df["Watch"] = df["brand"] + " " + df["model_name"]
    num = ["avg_est", "avg_orig", "avg_dep"]

    brand = pd.DataFrame(db.brand_stats(source))
    brand[num] = brand[num].astype(float)
    cond = pd.DataFrame(db.condition_stats(source))
    cond[num] = cond[num].astype(float)
    month = pd.DataFrame(db.monthly_activity(source))
    month[["avg_est", "avg_dep"]] = month[["avg_est", "avg_dep"]].astype(float)
    month["n"] = month["n"].astype(int)

    r1 = st.columns(2)
    with r1[0].container(border=True):
        fig = px.bar(brand, x="grp", y="avg_est", color="grp", color_discrete_sequence=ui.PALETTE, text=brand["avg_est"].map(ui.fmt_inr),
                     title="Brand-wise average estimated price", labels={"grp": "Brand", "avg_est": "Average estimated price (₹)"})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False)
        st.plotly_chart(ui.style_fig(fig), width="stretch")
    with r1[1].container(border=True):
        fig = px.bar(cond, x="grp", y="avg_est", color="grp", color_discrete_sequence=ui.PALETTE, text=cond["avg_est"].map(ui.fmt_inr),
                     title="Condition-wise average resale value", labels={"grp": "Condition", "avg_est": "Average resale value (₹)"},
                     category_orders={"grp": ["Excellent", "Good", "Fair", "Poor"]})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False)
        st.plotly_chart(ui.style_fig(fig), width="stretch")

    r2 = st.columns(2)
    with r2[0].container(border=True):
        fig = px.scatter(df, x="purchase_price", y="estimated_price", color="brand", color_discrete_sequence=ui.PALETTE, size="age_years",
                         hover_name="Watch", title="Original price vs resale price (bubble size = age)",
                         labels={"purchase_price": "Original price (₹)", "estimated_price": "Estimated resale (₹)", "brand": "Brand"})
        top = float(df["purchase_price"].max())
        fig.add_shape(type="line", x0=0, y0=0, x1=top, y1=top, line=dict(color="#9DB6E3", dash="dot"))
        st.plotly_chart(ui.style_fig(fig), width="stretch")
    with r2[1].container(border=True):
        fig = px.line(month, x="month", y="n", markers=True, title="Monthly estimation trends",
                      labels={"month": "Month", "n": "Estimations"})
        fig.update_traces(line_color="#1E6BFF", marker=dict(size=10, color="#22D3EE"))
        fig.update_xaxes(type="category")
        fig.update_yaxes(rangemode="tozero", dtick=1 if month["n"].max() < 8 else None)
        st.plotly_chart(ui.style_fig(fig), width="stretch")

    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        fig = px.bar(brand.sort_values("avg_dep"), x="avg_dep", y="grp", orientation="h",
                     text=brand.sort_values("avg_dep")["avg_dep"].map(lambda v: f"{v:.1f}%"),
                     title="Average depreciation percentage by brand", labels={"avg_dep": "Average depreciation (%)", "grp": ""})
        fig.update_traces(marker_color="#0EA5C6", textposition="outside", cliponaxis=False)
        c1.plotly_chart(ui.style_fig(fig, 320), width="stretch")
        c2.markdown(ui.kpi_card("Overall average depreciation", f"{df['depreciation_pct'].mean():.1f}%",
                                f"across {len(df)} records", "trend"), unsafe_allow_html=True)
