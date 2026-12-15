"""Shared Streamlit helpers: navigation, data-source filter, DataFrame builder."""
from typing import List, Optional

import pandas as pd
import streamlit as st

PAGES = [
    ("Dashboard", ":material/dashboard:"),
    ("Estimate Watch", ":material/watch:"),
    ("History", ":material/history:"),
    ("Compare", ":material/compare_arrows:"),
    ("Analytics", ":material/monitoring:"),
    ("Admin", ":material/admin_panel_settings:"),
]

SOURCE_OPTIONS = {"All records": None, "My estimations": "USER", "Reference models": "REFERENCE"}


def goto(page: str) -> None:
    """Button callback: switch the active page."""
    st.session_state["page"] = page


def source_filter(key: str) -> Optional[str]:
    choice = st.radio("Data shown", list(SOURCE_OPTIONS), horizontal=True, key=key,
                      help="Reference models are real watch models with web-sourced list prices and assumed age/condition. "
                           "'My estimations' are the ones you entered.")
    return SOURCE_OPTIONS[choice]


def to_df(rows: List[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    for col in ("purchase_price", "estimated_price", "value_difference", "depreciation_pct", "age_years"):
        if col in df:
            df[col] = df[col].astype(float)
    if "record_source" in df:
        df["Source"] = df["record_source"].map({"REFERENCE": "Reference", "USER": "Your estimate"})
    return df
