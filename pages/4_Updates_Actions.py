import streamlit as st
import pandas as pd

st.set_page_config(page_title="Updates & Actions", page_icon="📝", layout="wide")

from database.schema import initialize_database
from models.project import get_all_projects
from models.update import get_updates, add_update, get_action_items, upsert_action_item
from utils.rag_logic import rag_badge_html
from utils.date_utils import today_str

initialize_database()

st.markdown("## 📝 Updates & Action Items")

projects_df = get_all_projects()
proj_name_map = {p["name"]: int(p["id"]) for _, p in projects_df.iterrows()}
proj_id_map   = {int(p["id"]): p["name"] for _, p in projects_df.iterrows()}

tab_updates, tab_actions = st.tabs(["📋 Project Updates", "✅ Action Items"])

# ─────────────────────────────────────────────────────────────────
# Tab 1: Updates
# ─────────────────────────────────────────────────────────────────
with tab_updates:
    ucol1, ucol2 = st.columns([2, 1])
    with ucol1:
        proj_opts = ["All Projects"] + projects_df["name"].tolist()
        proj_sel  = st.selectbox("Filter by Project", proj_opts, key="upd_proj_filter")
        proj_id_filter = proj_name_map.get(proj_sel) if proj_sel != "All Projects" else None
    with ucol2:
        st.markdown("&nbsp;", unsafe_allow_html=True)
        show_add_update = st.toggle("Add New Update", key="show_add_upd")

    if show_add_update:
        st.markdown("---")
        st.markdown("#### ✍️ Log a Project Update")
        with st.form("add_update_form"):
            upd_proj = st.selectbox("Project *", projects_df["name"].tolist(), key="upd_proj_sel")
            upd_rag  = st.selectbox("RAG Status", ["Green", "Amber", "Red"], key="upd_rag")
            upd_c1, upd_c2 = st.columns(2)
            with upd_c1:
                upd_date   = st.text_input("Date (YYYY-MM-DD)", value=today_str(), key="upd_date")
                upd_author = st.text_input("Your Name", key="upd_author")
            with upd_c2:
                upd_highlights = st.text_area("Highlights / What went well", key="upd_highlights", height=80)
                upd_blockers   = st.text_area("Blockers / Issues", key="upd_blockers", height=80)
            upd_summary = st.text_area("Status Summary *", key="upd_summary", height=100)

            if st.form_submit_button("💾 Save Update", use_container_width=True):
                if not upd_summary or not upd_proj:
                    st.error("Project and Summary are required.")
                else:
                    add_update({
                        "project_id":  proj_name_map[upd_proj],
                        "update_date": upd_date,
                        "author":      upd_author,
                        "summary":     upd_summary,
                        "highlights":  upd_highlights,
                        "blockers":    upd_blockers,
                        "rag_status":  upd_rag,
                    })
                    st.success("✅ Update saved!")
                    st.rerun()
        st.markdown("---")

    updates_df = get_updates(project_id=proj_id_filter)
    if updates_df.empty:
        st.info("No updates found.")
    else:
        for _, upd in updates_df.iterrows():
            proj_name_upd = proj_id_map.get(int(upd.get("project_id", 0)), "Unknown")
            rag = upd.get("rag_status", "")
            label = f"**{upd.get('update_date','')}** · {proj_name_upd} · {upd.get('author','')} · {rag}"
            with st.expander(label):
                st.markdown(rag_badge_html(rag), unsafe_allow_html=True)
                st.markdown("**Status Summary:**")
                st.write(upd.get("summary", "—"))
                if upd.get("highlights"):
                    st.markdown(f"✅ **Highlights:** {upd['highlights']}")
                if upd.get("blockers"):
                    st.markdown(f"🚫 **Blockers:** {upd['blockers']}")

# ─────────────────────────────────────────────────────────────────
# Tab 2: Action Items
# ─────────────────────────────────────────────────────────────────
with tab_actions:
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        act_proj_opts = ["All Projects"] + projects_df["name"].tolist()
        act_proj_sel  = st.selectbox("Project", act_proj_opts, key="act_proj_filter")
        act_proj_id   = proj_name_map.get(act_proj_sel) if act_proj_sel != "All Projects" else None
    with fc2:
        status_opts = ["Open", "In Progress", "Closed", "Cancelled"]
        status_filter = st.multiselect("Status", status_opts, default=["Open", "In Progress"])
    with fc3:
        pri_opts = ["All", "High", "Medium", "Low"]
        pri_filter = st.selectbox("Priority", pri_opts, key="act_pri_filter")
    with fc4:
        owner_search = st.text_input("Owner search", key="act_owner_search")

    show_add_action = st.toggle("Add New Action Item", key="show_add_action")

    if show_add_action:
        st.markdown("---")
        st.markdown("#### ➕ New Action Item")
        with st.form("add_action_form"):
            ac1, ac2 = st.columns(2)
            with ac1:
                act_proj  = st.selectbox("Project", projects_df["name"].tolist(), key="act_add_proj")
                act_title = st.text_input("Action Title *", key="act_add_title")
                act_owner = st.text_input("Owner *", key="act_add_owner")
            with ac2:
                act_due    = st.text_input("Due Date (YYYY-MM-DD)", key="act_add_due")
                act_status = st.selectbox("Status", ["Open","In Progress"], key="act_add_status")
                act_pri    = st.selectbox("Priority", ["High","Medium","Low"], key="act_add_pri")
            act_desc = st.text_area("Description", key="act_add_desc", height=60)
            if st.form_submit_button("💾 Save Action", use_container_width=True):
                if not act_title or not act_owner:
                    st.error("Title and Owner are required.")
                else:
                    upsert_action_item({
                        "project_id":  proj_name_map.get(act_proj),
                        "title":       act_title,
                        "description": act_desc,
                        "owner":       act_owner,
                        "due_date":    act_due,
                        "status":      act_status,
                        "priority":    act_pri,
                    })
                    st.success("✅ Action item saved!")
                    st.rerun()
        st.markdown("---")

    actions_df = get_action_items(
        project_id=act_proj_id,
        status_filter=status_filter if status_filter else None,
    )
    if pri_filter != "All":
        actions_df = actions_df[actions_df["priority"] == pri_filter]
    if owner_search:
        actions_df = actions_df[actions_df["owner"].str.contains(owner_search, case=False, na=False)]

    st.markdown(f"**{len(actions_df)} action items**")

    if actions_df.empty:
        st.info("No action items matching filters.")
    else:
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        for _, act in actions_df.iterrows():
            is_overdue = act.get("is_overdue", 0) == 1
            pri = act.get("priority", "Medium")
            border = "#C00000" if is_overdue else "#FFC000" if pri == "High" else "#ddd"
            bg = "#FFF8F8" if is_overdue else "#FAFAFA"

            st.markdown(
                f'<div style="border-left:4px solid {border};border-radius:0 8px 8px 0;'
                f'padding:12px 16px;background:{bg};margin-bottom:8px">',
                unsafe_allow_html=True
            )
            ac1, ac2, ac3 = st.columns([3, 2, 1.5])
            with ac1:
                st.markdown(f"**{act.get('title','—')}**")
                st.caption(f"📁 {act.get('project_name','—')}  ·  👤 {act.get('owner','—')}")
                if act.get("description"):
                    st.caption(act["description"][:100])
            with ac2:
                overdue_label = " ⚠️ OVERDUE" if is_overdue else ""
                st.caption(f"**Due:** {act.get('due_date','—')}{overdue_label}")
                st.caption(f"**Status:** {act.get('status','—')}")
            with ac3:
                colour = "#C00000" if pri == "High" else "#BF8F00" if pri == "Medium" else "#375623"
                st.markdown(f'<span style="color:{colour};font-weight:bold">▶ {pri}</span>',
                            unsafe_allow_html=True)
                new_status = st.selectbox(
                    "Update status",
                    ["Open", "In Progress", "Closed", "Cancelled"],
                    index=["Open","In Progress","Closed","Cancelled"].index(act.get("status","Open")),
                    key=f"act_status_{act['id']}",
                    label_visibility="collapsed",
                )
                if new_status != act.get("status"):
                    upsert_action_item({"id": int(act["id"]), "status": new_status})
                    st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
