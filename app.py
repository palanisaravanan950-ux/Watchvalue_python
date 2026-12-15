"""WATCHVALUE - Intelligent Watch Resale Price Estimation (Streamlit entry point)."""
import streamlit as st

from config import APP_NAME, DB_CONFIG, DB_NAME, LOGO_PATH
from utils import ui

st.set_page_config(page_title=f"{APP_NAME} | Watch resale estimation", page_icon=str(ui.ensure_logo()),
                   layout="wide", initial_sidebar_state="expanded")

import database as db  # noqa: E402
from modules import admin, analytics, comparison, dashboard, estimator, history  # noqa: E402
from utils.common import PAGES, goto  # noqa: E402

ui.inject_css()

# ------------------------------------------------------------------ database
try:
    if "db_ready" not in st.session_state:
        db.init_database()
        st.session_state["db_ready"] = True
except Exception as exc:  # noqa: BLE001
    st.error("WATCHVALUE could not connect to MySQL.")
    st.markdown(f"**Details:** `{exc}`")
    st.markdown(f"Check that MySQL is running on `{DB_CONFIG['host']}:{DB_CONFIG['port']}` and that the user "
                f"`{DB_CONFIG['user']}` and its password are correct in `config.py` (or the `WV_DB_*` environment variables). "
                f"The app creates the `{DB_NAME}` database and tables automatically.")
    st.stop()

ROUTES = {
    "Dashboard": dashboard.render, "Estimate Watch": estimator.render, "History": history.render,
    "Compare": comparison.render, "Analytics": analytics.render, "Admin": admin.render,
}
st.session_state.setdefault("page", "Dashboard")


# ------------------------------------------------------------------- sidebar
def _search_changed() -> None:
    term = st.session_state.get("global_search", "").strip()
    if term:
        st.session_state["hist_search"] = term
        goto("History")


with st.sidebar:
    ui.sidebar_brand()
    for name, icon in PAGES:
        st.button(name, icon=icon, key=f"nav_{name}", on_click=goto, args=(name,), width="stretch",
                  type="primary" if st.session_state["page"] == name else "secondary")
    st.markdown('<div class="side-note"><b>Estimated values only.</b><br>Results come from a transparent depreciation '
                'formula and are not guaranteed selling prices.</div>', unsafe_allow_html=True)

# -------------------------------------------------------------------- top bar
c_search, c_bell, c_user = st.columns([6, 0.8, 1.6], vertical_alignment="center")
c_search.text_input("Search", key="global_search", placeholder="Search a brand or model and press Enter",
                    label_visibility="collapsed", icon=":material/search:", on_change=_search_changed)
with c_bell.popover("", icon=":material/notifications:", width="stretch"):
    st.markdown("**Recent activity**")
    recent = db.fetch_estimations(limit=5)
    if not recent:
        st.caption("No estimations yet.")
    for r in recent:
        st.markdown(f"**{ui.esc(r['brand'])} {ui.esc(r['model_name'])}**  \n"
                    f"{ui.fmt_inr(r['estimated_price'])} · {r['created_at'].strftime('%d %b, %H:%M')}")
admin_user = st.session_state.get("admin")
with c_user.popover(admin_user["username"] if admin_user else "Guest", icon=":material/account_circle:", width="stretch"):
    if admin_user:
        st.markdown("Signed in as **administrator**.")
        st.button("Open admin dashboard", on_click=goto, args=("Admin",), key="prof_admin")
        if st.button("Log out", key="prof_logout"):
            st.session_state.pop("admin", None)
            st.rerun()
    else:
        st.markdown("Browsing as **guest**. Sign in on the Admin page to manage records.")
        st.button("Admin sign in", on_click=goto, args=("Admin",), key="prof_login")

ROUTES[st.session_state["page"]]()
