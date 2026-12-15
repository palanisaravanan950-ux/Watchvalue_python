"""Estimation History: search, filter, sort, view details, delete."""
from datetime import date

import streamlit as st

import database as db
from config import BASE_DIR, CONDITIONS
from utils import ui
from utils.common import SOURCE_OPTIONS, to_df
from utils.date_calculator import calculate_age


def render() -> None:
    ui.page_header("Estimation History", "Every estimation saved in MySQL. Search, filter, inspect or remove records.")

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.6, 1, 1.2, 1.2])
        search = c1.text_input("Search by brand or model", key="hist_search", placeholder="e.g. Seiko")
        condition = c2.selectbox("Condition", ["All"] + CONDITIONS, key="hist_cond")
        src_label = c3.selectbox("Record type", list(SOURCE_OPTIONS), key="hist_src")
        sort = c4.selectbox("Sort by", list(db.SORT_OPTIONS), key="hist_sort")
        use_date = st.checkbox("Filter by estimation date", key="hist_use_date")
        d_from = d_to = None
        if use_date:
            e1, e2 = st.columns(2)
            d_from = e1.date_input("From", value=date.today().replace(day=1), key="hist_from")
            d_to = e2.date_input("To", value=date.today(), key="hist_to")
            if d_from > d_to:
                st.error("'From' date must not be after 'To' date.")
                return

    rows = db.fetch_estimations(search, condition, d_from, d_to, SOURCE_OPTIONS[src_label], sort)
    st.caption(f"{len(rows)} record(s) found")
    if not rows:
        st.info("No estimations match these filters.")
        return

    df = to_df(rows)
    view = df[["id", "brand", "model_name", "condition", "purchase_price", "estimated_price",
               "depreciation_pct", "created_at", "Source"]].rename(columns={
        "id": "ID", "brand": "Brand", "model_name": "Model", "condition": "Condition",
        "purchase_price": "Original", "estimated_price": "Estimated resale",
        "depreciation_pct": "Depreciation", "created_at": "Estimated on"})
    event = st.dataframe(view, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                         key="hist_table", column_config={
        "Original": st.column_config.NumberColumn(format="₹%d"),
        "Estimated resale": st.column_config.NumberColumn(format="₹%d"),
        "Depreciation": st.column_config.NumberColumn(format="%.1f%%"),
        "Estimated on": st.column_config.DatetimeColumn(format="DD MMM YYYY, HH:mm")})

    selected = event.selection.rows
    if not selected:
        st.caption("Select a row to view its details or delete it.")
        return
    _details(int(df.iloc[selected[0]]["id"]))


def _details(est_id: int) -> None:
    rec = db.get_estimation(est_id)
    if rec is None:
        st.warning("This record no longer exists.")
        return
    age_now = calculate_age(rec["purchase_date"])
    with st.container(border=True):
        left, right = st.columns([1.4, 1], gap="large")
        with left:
            pill = "pill-ref" if rec["record_source"] == "REFERENCE" else "pill-user"
            st.markdown(f"### {ui.esc(rec['brand'])} {ui.esc(rec['model_name'])} "
                        f"<span class='pill {pill}'>{ui.badge(rec['record_source'])}</span>", unsafe_allow_html=True)
            rows = [
                ("Category", rec["category"]), ("Condition", rec["condition"]),
                ("Original purchase price", ui.fmt_inr(rec["purchase_price"])),
                ("Purchase date", rec["purchase_date"].strftime("%d %b %Y")),
                ("Age today", age_now["label"]),
                ("Age when estimated", f"{rec['age_years']:.2f} years ({rec['age_days']} days)"),
                ("Original box", "Yes" if rec["has_box"] else "No"),
                ("Original invoice", "Yes" if rec["has_invoice"] else "No"),
                ("Depreciation", f"{float(rec['depreciation_pct']):.1f}%"),
                ("Estimated resale price", ui.fmt_inr(rec["estimated_price"])),
                ("Value difference", ui.fmt_inr(rec["value_difference"])),
                ("Estimated on", rec["created_at"].strftime("%d %b %Y, %H:%M")),
            ]
            st.markdown("".join(f'<div class="detail-row"><span>{ui.esc(a)}</span><span><b>{ui.esc(b)}</b></span></div>'
                                for a, b in rows), unsafe_allow_html=True)
            if rec["source_note"]:
                st.caption(rec["source_note"])
            ui.disclaimer()
        with right:
            if rec["image_path"] and (BASE_DIR / rec["image_path"]).exists():
                st.image(str(BASE_DIR / rec["image_path"]), width="stretch")
            else:
                st.markdown(f'<div style="text-align:center">{ui.watch_svg(220, animate=False)}</div>', unsafe_allow_html=True)
            _delete_controls(rec)


def _delete_controls(rec: dict) -> None:
    if rec["record_source"] == "REFERENCE":
        st.caption("Reference records can only be removed from the Admin dashboard.")
        return
    key = f"confirm_del_{rec['id']}"
    if not st.session_state.get(key):
        if st.button("Delete this estimation", key=f"del_{rec['id']}", icon=":material/delete:"):
            st.session_state[key] = True
            st.rerun()
    else:
        st.warning("Delete this record permanently?")
        a, b = st.columns(2)
        if a.button("Yes, delete", type="primary", key=f"yes_{rec['id']}"):
            db.delete_estimation(rec["id"])
            if rec["image_path"]:
                (BASE_DIR / rec["image_path"]).unlink(missing_ok=True)
            st.session_state.pop(key, None)
            st.session_state.pop("hist_table", None)
            st.toast("Estimation deleted.")
            st.rerun()
        if b.button("Cancel", key=f"no_{rec['id']}"):
            st.session_state.pop(key, None)
            st.rerun()
