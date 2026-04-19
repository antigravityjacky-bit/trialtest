import streamlit as st
import pandas as pd

st.set_page_config(page_title="Milestones", page_icon="🗓️", layout="wide")

from database.schema import initialize_database
from models.project import get_all_projects
from models.milestone import get_milestones, upsert_milestone, auto_update_overdue
from utils.chart_builders import milestone_timeline
from utils.date_utils import today_str

initialize_database()
auto_update_overdue()

st.markdown("## 🗓️ Milestone Tracker")

projects_df = get_all_projects()
proj_name_map = {p["name"]: int(p["id"]) for _, p in projects_df.iterrows()}
proj_id_map   = {int(p["id"]): p["name"] for _, p in projects_df.iterrows()}

# ── Filters ──
fc1, fc2, fc3, fc4 = st.columns(4)
with fc1:
    ms_proj_opts = ["All Projects"] + projects_df["name"].tolist()
    ms_proj_sel  = st.selectbox("Project", ms_proj_opts, key="ms_proj_filter")
    ms_proj_id   = proj_name_map.get(ms_proj_sel) if ms_proj_sel != "All Projects" else None
with fc2:
    status_opts = ["All", "Pending", "At Risk", "Overdue", "Complete"]
    ms_status   = st.selectbox("Status", status_opts, key="ms_status_filter")
with fc3:
    date_from = st.text_input("From (YYYY-MM-DD)", key="ms_date_from")
with fc4:
    date_to = st.text_input("To (YYYY-MM-DD)", key="ms_date_to")

ms_df = get_milestones(project_id=ms_proj_id)
if ms_status != "All":
    ms_df = ms_df[ms_df["status"] == ms_status]
if date_from:
    ms_df = ms_df[ms_df["due_date"] >= date_from]
if date_to:
    ms_df = ms_df[ms_df["due_date"] <= date_to]

# ── Summary Tiles ──
total_ms   = len(ms_df)
overdue_ms = len(ms_df[ms_df["status"] == "Overdue"])
at_risk_ms = len(ms_df[ms_df["status"] == "At Risk"])
complete_ms = len(ms_df[ms_df["status"] == "Complete"])
pending_ms = len(ms_df[ms_df["status"] == "Pending"])

t1, t2, t3, t4, t5 = st.columns(5)
for col, val, label, colour in [
    (t1, total_ms,    "Total",    "#1F3864"),
    (t2, complete_ms, "Complete", "#375623"),
    (t3, pending_ms,  "Pending",  "#1F3864"),
    (t4, at_risk_ms,  "At Risk",  "#BF8F00"),
    (t5, overdue_ms,  "Overdue",  "#C00000"),
]:
    with col:
        st.markdown(
            f'<div style="background:{colour};border-radius:8px;padding:14px;text-align:center;color:white">'
            f'<div style="font-size:2rem;font-weight:800">{val}</div>'
            f'<div style="font-size:0.8rem;opacity:0.9">{label}</div></div>',
            unsafe_allow_html=True
        )

st.markdown("---")

# ── Timeline Chart ──
st.markdown("### 📈 Milestone Timeline")
if not ms_df.empty:
    st.plotly_chart(milestone_timeline(ms_df), use_container_width=True)
else:
    st.info("No milestones to display.")

st.markdown("---")

# ── Milestone Table ──
st.markdown("### 📋 Milestone List")

if ms_df.empty:
    st.info("No milestones found.")
else:
    show_cols = ["project_name", "name", "due_date", "status", "owner", "description"]
    avail = [c for c in show_cols if c in ms_df.columns]
    ms_show = ms_df[avail].copy()
    ms_show.columns = [c.replace("_", " ").title() for c in avail]

    def colour_ms_status(val):
        m = {"Overdue":  "background-color:#FFE8E8;color:#C00000;font-weight:bold",
             "At Risk":  "background-color:#FFF2CC;color:#7F6000;font-weight:bold",
             "Complete": "background-color:#E2EFDA;color:#375623",
             "Pending":  ""}
        return m.get(val, "")

    st.dataframe(
        ms_show.style.applymap(colour_ms_status, subset=["Status"]),
        use_container_width=True,
        hide_index=True,
    )

st.markdown("---")

# ── Add / Edit Milestone ──
with st.expander("➕ Add / Update Milestone"):
    with st.form("ms_form"):
        mc1, mc2 = st.columns(2)
        with mc1:
            ms_proj     = st.selectbox("Project *", projects_df["name"].tolist(), key="ms_add_proj")
            ms_name     = st.text_input("Milestone Name *", key="ms_add_name")
            ms_due      = st.text_input("Due Date (YYYY-MM-DD) *", key="ms_add_due")
        with mc2:
            ms_owner    = st.text_input("Owner", key="ms_add_owner")
            ms_status_new = st.selectbox("Status", ["Pending","At Risk","Overdue","Complete"],
                                          key="ms_add_status")
            ms_completed = st.text_input("Completed Date (if done, YYYY-MM-DD)", key="ms_add_completed")
        ms_desc = st.text_area("Description", key="ms_add_desc", height=60)

        if st.form_submit_button("💾 Save Milestone", use_container_width=True):
            if not ms_name or not ms_due or not ms_proj:
                st.error("Project, Name, and Due Date are required.")
            else:
                upsert_milestone({
                    "project_id":      proj_name_map[ms_proj],
                    "name":            ms_name,
                    "due_date":        ms_due,
                    "completed_date":  ms_completed or None,
                    "status":          ms_status_new,
                    "description":     ms_desc,
                    "owner":           ms_owner,
                })
                st.success("✅ Milestone saved!")
                st.rerun()
