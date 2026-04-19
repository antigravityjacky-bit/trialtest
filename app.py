import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Transformation Office",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

from database.schema import initialize_database, needs_seeding
from database.seed_data import run_seed
from models.project import get_all_projects, get_risks
from models.stakeholder import get_stakeholders, count_overdue
from models.update import get_action_items, count_overdue_actions
from models.milestone import get_milestones, auto_update_overdue
from utils.rag_logic import RAG_COLOURS, rag_badge_html
from utils.chart_builders import rag_donut, completion_bar, project_gantt, budget_bar
from utils.date_utils import format_date

initialize_database()
auto_update_overdue()
if needs_seeding():
    run_seed()

st.markdown("""
<style>
    .metric-card {
        background: #1F3864;
        border-radius: 10px;
        padding: 20px 16px;
        text-align: center;
        color: white;
    }
    .metric-card .value { font-size: 2.6rem; font-weight: 800; line-height: 1.1; }
    .metric-card .label { font-size: 0.85rem; opacity: 0.85; margin-top: 4px; }
    .metric-card.red    { background: #C00000; }
    .metric-card.amber  { background: #BF8F00; }
    .metric-card.green  { background: #375623; }
    .metric-card.warn   { background: #833C00; }
    .project-card {
        border: 1px solid #ddd;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 12px;
        background: #FAFAFA;
    }
    .section-title { font-size: 1.1rem; font-weight: 700; color: #1F3864; margin-bottom: 8px; }
    .tag {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        margin: 2px;
    }
    .tag-green  { background:#E2EFDA; color:#375623; }
    .tag-amber  { background:#FFF2CC; color:#7F6000; }
    .tag-red    { background:#FFE8E8; color:#C00000; }
    .tag-blue   { background:#DAE8FC; color:#1F3864; }
    div[data-testid="stHorizontalBlock"] > div { padding: 0 6px; }
</style>
""", unsafe_allow_html=True)

st.markdown("## 🏢 Transformation Office — Portfolio Dashboard")
st.caption(f"Live view of all transformation projects · Refresh to update")

# ── KPI tiles ──────────────────────────────────────────────────────────────────
projects_df = get_all_projects()
total_projects   = len(projects_df)
red_projects     = int((projects_df["rag_status"] == "Red").sum())
overdue_actions  = count_overdue_actions()
contacts_due     = count_overdue()

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="metric-card"><div class="value">{total_projects}</div><div class="label">Active Projects</div></div>', unsafe_allow_html=True)
with c2:
    cls = "red" if red_projects > 0 else ""
    st.markdown(f'<div class="metric-card {cls}"><div class="value">{red_projects}</div><div class="label">🔴 Critical (Red)</div></div>', unsafe_allow_html=True)
with c3:
    cls = "warn" if overdue_actions > 0 else ""
    st.markdown(f'<div class="metric-card {cls}"><div class="value">{overdue_actions}</div><div class="label">⚠️ Overdue Actions</div></div>', unsafe_allow_html=True)
with c4:
    cls = "amber" if contacts_due > 0 else ""
    st.markdown(f'<div class="metric-card {cls}"><div class="value">{contacts_due}</div><div class="label">📞 Contacts Due</div></div>', unsafe_allow_html=True)

st.markdown("---")

# ── RAG Portfolio Table ────────────────────────────────────────────────────────
st.markdown("### 📋 Portfolio Status")

display_cols = ["name", "programme", "phase", "rag_status", "pct_complete", "owner",
                "open_milestones", "overdue_actions", "open_risks"]
avail_cols = [c for c in display_cols if c in projects_df.columns]
table_df = projects_df[avail_cols].copy()
table_df.columns = [c.replace("_", " ").title() for c in avail_cols]

def colour_rag(val):
    mapping = {"Green": "background-color:#00B050;color:white;font-weight:bold",
               "Amber": "background-color:#FFC000;color:#333;font-weight:bold",
               "Red":   "background-color:#FF0000;color:white;font-weight:bold"}
    return mapping.get(val, "")

styled = table_df.style.applymap(colour_rag, subset=["Rag Status"])
st.dataframe(styled, use_container_width=True, hide_index=True, height=250)

st.markdown("---")

# ── Charts ─────────────────────────────────────────────────────────────────────
col_left, col_right = st.columns(2)
with col_left:
    st.plotly_chart(rag_donut(projects_df), use_container_width=True)
with col_right:
    st.plotly_chart(completion_bar(projects_df), use_container_width=True)

# ── Gantt ──────────────────────────────────────────────────────────────────────
st.markdown("### 📅 Project Timeline")
st.plotly_chart(project_gantt(projects_df), use_container_width=True)

st.markdown("---")

# ── Alerts row ────────────────────────────────────────────────────────────────
col_alert, col_ms = st.columns(2)

with col_alert:
    st.markdown("### 📞 Stakeholder Contact Alerts")
    sh_df = get_stakeholders()
    overdue_sh = sh_df[sh_df["is_overdue"] == True][
        ["name", "role", "communication_frequency", "days_since_contact", "projects"]
    ].head(8)
    if overdue_sh.empty:
        st.success("All stakeholders contacted within schedule.")
    else:
        overdue_sh.columns = ["Name", "Role", "Frequency", "Days Since Contact", "Projects"]
        def highlight_days(val):
            if isinstance(val, (int, float)):
                return "color: #C00000; font-weight: bold" if val > 30 else "color: #BF8F00"
            return ""
        st.dataframe(
            overdue_sh.style.applymap(highlight_days, subset=["Days Since Contact"]),
            use_container_width=True,
            hide_index=True,
        )

with col_ms:
    st.markdown("### 🎯 Upcoming Milestones (Next 30 Days)")
    ms_df = get_milestones(upcoming_days=30)
    ms_df = ms_df[ms_df["status"] != "Complete"]
    if ms_df.empty:
        st.info("No milestones due in the next 30 days.")
    else:
        ms_show = ms_df[["project_name", "name", "due_date", "status", "owner"]].copy()
        ms_show.columns = ["Project", "Milestone", "Due Date", "Status", "Owner"]
        def colour_status(val):
            m = {"Overdue": "background-color:#FFE8E8;color:#C00000;font-weight:bold",
                 "At Risk":  "background-color:#FFF2CC;color:#7F6000;font-weight:bold",
                 "Pending":  ""}
            return m.get(val, "")
        st.dataframe(
            ms_show.style.applymap(colour_status, subset=["Status"]),
            use_container_width=True,
            hide_index=True,
        )

st.markdown("---")

# ── Overdue actions ───────────────────────────────────────────────────────────
st.markdown("### ⚠️ Overdue Action Items")
actions_df = get_action_items(status_filter=["Open", "In Progress"])
if "is_overdue" in actions_df.columns:
    overdue_act = actions_df[actions_df["is_overdue"] == 1]
else:
    overdue_act = pd.DataFrame()

if overdue_act.empty:
    st.success("No overdue action items.")
else:
    show_cols = ["project_name", "title", "owner", "due_date", "priority", "status"]
    avail = [c for c in show_cols if c in overdue_act.columns]
    act_show = overdue_act[avail].copy()
    act_show.columns = [c.replace("_", " ").title() for c in avail]
    def colour_priority(val):
        m = {"High": "background-color:#FFE8E8;color:#C00000;font-weight:bold",
             "Medium": "background-color:#FFF2CC;color:#7F6000",
             "Low": ""}
        return m.get(val, "")
    st.dataframe(
        act_show.style.applymap(colour_priority, subset=["Priority"]),
        use_container_width=True,
        hide_index=True,
    )

st.markdown("---")
st.caption("Transformation Office Portfolio Management System · Data stored locally in SQLite · Navigate using the sidebar ↑")
