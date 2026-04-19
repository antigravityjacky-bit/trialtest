import streamlit as st
import pandas as pd

st.set_page_config(page_title="Projects", page_icon="🗂️", layout="wide")

from database.schema import initialize_database
from models.project import (get_all_projects, get_project_by_id, get_team_members,
                             get_workstreams, get_risks, upsert_project,
                             upsert_team_member, delete_team_member, upsert_risk, upsert_workstream)
from models.update import get_updates, get_action_items
from models.milestone import get_milestones
from utils.rag_logic import RAG_COLOURS, rag_badge_html
from utils.date_utils import format_date
from utils.chart_builders import milestone_timeline

initialize_database()

st.markdown("""
<style>
.proj-card { border:1px solid #ddd; border-radius:10px; padding:18px; background:#FAFAFA; margin-bottom:14px; }
.proj-title { font-size:1.25rem; font-weight:800; color:#1F3864; }
.section-hdr { font-size:0.9rem; font-weight:700; color:#1F3864; text-transform:uppercase;
               letter-spacing:0.05em; margin-top:12px; margin-bottom:4px; }
.chip { display:inline-block; padding:2px 10px; border-radius:12px; font-size:0.78rem;
        font-weight:600; margin:2px; background:#DAE8FC; color:#1F3864; }
</style>
""", unsafe_allow_html=True)

st.markdown("## 🗂️ Projects")

tab_list, tab_detail, tab_edit = st.tabs(["📋 Project List", "🔍 Project Detail", "✏️ Add / Edit Project"])

# ─────────────────────────────────────────────────────────────────
# Tab 1: Project List
# ─────────────────────────────────────────────────────────────────
with tab_list:
    col_f1, col_f2, col_f3, col_f4 = st.columns(4)
    with col_f1:
        prog_opts = ["All"] + sorted(get_all_projects()["programme"].dropna().unique().tolist())
        prog_filter = st.selectbox("Programme", prog_opts, key="prog_filter")
    with col_f2:
        phase_opts = ["All", "Initiation", "Planning", "Execution", "Closure"]
        phase_filter = st.selectbox("Phase", phase_opts, key="phase_filter")
    with col_f3:
        rag_opts = ["All", "Red", "Amber", "Green"]
        rag_filter = st.selectbox("RAG Status", rag_opts, key="rag_filter")
    with col_f4:
        search = st.text_input("Search project name", key="proj_search")

    projects_df = get_all_projects()
    if prog_filter != "All":
        projects_df = projects_df[projects_df["programme"] == prog_filter]
    if phase_filter != "All":
        projects_df = projects_df[projects_df["phase"] == phase_filter]
    if rag_filter != "All":
        projects_df = projects_df[projects_df["rag_status"] == rag_filter]
    if search:
        projects_df = projects_df[projects_df["name"].str.contains(search, case=False, na=False)]

    st.markdown(f"**{len(projects_df)} projects** matching filters")

    for _, proj in projects_df.iterrows():
        rag = proj.get("rag_status", "Amber")
        rag_info = RAG_COLOURS.get(rag, RAG_COLOURS["Amber"])
        pct = proj.get("pct_complete", 0)

        with st.container():
            st.markdown('<div class="proj-card">', unsafe_allow_html=True)
            hcol1, hcol2 = st.columns([6, 1])
            with hcol1:
                st.markdown(f'<div class="proj-title">{proj["name"]}</div>', unsafe_allow_html=True)
                st.caption(f'{proj.get("programme","")} · {proj.get("phase","")} · Owner: {proj.get("owner","")}')
            with hcol2:
                st.markdown(rag_badge_html(rag), unsafe_allow_html=True)
                st.caption(f"{pct:.0f}% done")

            st.markdown(f'<div class="section-hdr">Objective</div>', unsafe_allow_html=True)
            st.write(proj.get("objective") or "—")

            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown('<div class="section-hdr">Timeline</div>', unsafe_allow_html=True)
                st.caption(f"{format_date(proj.get('start_date'))} → {format_date(proj.get('end_date'))}")
                st.progress(int(pct) / 100)
            with c2:
                st.markdown('<div class="section-hdr">Budget (HK$)</div>', unsafe_allow_html=True)
                budget = proj.get("budget_hkd", 0) or 0
                spend  = proj.get("spend_to_date", 0) or 0
                st.caption(f"Budget: **HK${budget:,.0f}**")
                st.caption(f"Spend:  HK${spend:,.0f} ({(spend/budget*100) if budget else 0:.0f}%)")
            with c3:
                st.markdown('<div class="section-hdr">Health</div>', unsafe_allow_html=True)
                st.caption(f"Open Milestones: {proj.get('open_milestones', 0)}")
                st.caption(f"Overdue Actions: {proj.get('overdue_actions', 0)}")
                st.caption(f"Open Risks: {proj.get('open_risks', 0)}")

            if st.button("View Detail →", key=f"view_{proj['id']}"):
                st.session_state["selected_project_id"] = int(proj["id"])
                st.session_state["active_tab"] = "detail"
                st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────
# Tab 2: Project Detail
# ─────────────────────────────────────────────────────────────────
with tab_detail:
    projects_df_all = get_all_projects()
    proj_names = ["— Select a project —"] + projects_df_all["name"].tolist()
    proj_ids   = [None] + projects_df_all["id"].tolist()

    default_idx = 0
    if "selected_project_id" in st.session_state:
        sel_id = st.session_state["selected_project_id"]
        if sel_id in proj_ids:
            default_idx = proj_ids.index(sel_id)

    selected_name = st.selectbox("Select Project", proj_names, index=default_idx, key="detail_proj_sel")
    sel_idx = proj_names.index(selected_name)
    selected_id = proj_ids[sel_idx]

    if not selected_id:
        st.info("Select a project above to view its full detail.")
    else:
        proj = get_project_by_id(selected_id)
        if not proj:
            st.error("Project not found.")
        else:
            rag = proj.get("rag_status", "Amber")
            pct = proj.get("pct_complete", 0)

            # ── Header ──
            h1, h2 = st.columns([5, 1])
            with h1:
                st.markdown(f"## {proj['name']}")
                st.caption(f"Programme: {proj.get('programme','')}  ·  Phase: {proj.get('phase','')}  ·  Priority: {proj.get('priority','')}")
            with h2:
                st.markdown(rag_badge_html(rag), unsafe_allow_html=True)

            st.markdown("---")

            # 8-item card layout
            left, right = st.columns(2)

            with left:
                st.markdown("#### 🎯 Objective")
                st.write(proj.get("objective") or "—")

                st.markdown("#### 👥 Team Members")
                team_df = get_team_members(selected_id)
                if team_df.empty:
                    st.caption(f"Project Owner: {proj.get('owner','—')}")
                else:
                    for _, m in team_df.iterrows():
                        st.markdown(f"- **{m['name']}** — {m.get('role','')}  `{m.get('department','')}`")

                st.markdown("#### 📅 Timeline")
                st.caption(f"{format_date(proj.get('start_date'))} → {format_date(proj.get('end_date'))}")
                st.progress(int(pct) / 100)
                st.caption(f"{pct:.0f}% complete")

                st.markdown("#### 🚦 As-Is Status")
                st.markdown(rag_badge_html(rag), unsafe_allow_html=True)
                st.write(proj.get("as_is_status") or "—")

            with right:
                st.markdown("#### ➡️ Next Steps")
                next_steps = proj.get("next_steps") or "—"
                for i, step in enumerate(next_steps.split("\n"), 1):
                    if step.strip():
                        st.markdown(f"{i}. {step.strip()}")

                st.markdown("#### ⚠️ Top Risks")
                risks_df = get_risks(project_id=selected_id, open_only=True)
                if risks_df.empty:
                    st.caption("No open risks.")
                else:
                    for _, r in risks_df.head(4).iterrows():
                        prob = r.get("probability", "")
                        imp  = r.get("impact", "")
                        colour = "#FFE8E8" if prob == "High" else "#FFF2CC" if prob == "Medium" else "#E2EFDA"
                        st.markdown(
                            f'<div style="background:{colour};border-radius:6px;padding:6px 10px;margin-bottom:4px">'
                            f'<b>{r["title"]}</b> &nbsp; P:{prob} / I:{imp}<br>'
                            f'<small>{r.get("mitigation","")[:80]}</small></div>',
                            unsafe_allow_html=True
                        )

                st.markdown("#### 📋 Project Details")
                st.caption(f"**Phase:** {proj.get('phase','—')}")
                st.caption(f"**Budget:** HK${proj.get('budget_hkd',0):,.0f}")
                st.caption(f"**Spend to Date:** HK${proj.get('spend_to_date',0):,.0f}")
                ws_df = get_workstreams(selected_id)
                st.caption(f"**Workstreams:** {len(ws_df)}")

            st.markdown("---")

            # Workstreams
            st.markdown("#### 🔧 Workstreams")
            if ws_df.empty:
                st.info("No workstreams defined.")
            else:
                ws_show = ws_df[["name", "lead", "rag_status", "pct_complete"]].copy()
                ws_show.columns = ["Workstream", "Lead", "RAG", "% Complete"]
                def colour_ws_rag(val):
                    m = {"Green": "background-color:#00B050;color:white;font-weight:bold",
                         "Amber": "background-color:#FFC000;color:#333;font-weight:bold",
                         "Red":   "background-color:#FF0000;color:white;font-weight:bold"}
                    return m.get(val, "")
                st.dataframe(ws_show.style.applymap(colour_ws_rag, subset=["RAG"]),
                             use_container_width=True, hide_index=True)

            # Milestones
            st.markdown("#### 🗓️ Milestones")
            ms_df = get_milestones(project_id=selected_id)
            if not ms_df.empty:
                ms_show = ms_df[["name", "due_date", "status", "owner"]].copy()
                ms_show.columns = ["Milestone", "Due Date", "Status", "Owner"]
                def colour_ms(val):
                    m = {"Overdue": "background-color:#FFE8E8;color:#C00000;font-weight:bold",
                         "At Risk": "background-color:#FFF2CC;color:#7F6000;font-weight:bold",
                         "Complete": "background-color:#E2EFDA;color:#375623",
                         "Pending": ""}
                    return m.get(val, "")
                st.dataframe(ms_show.style.applymap(colour_ms, subset=["Status"]),
                             use_container_width=True, hide_index=True)

            # Updates
            st.markdown("#### 📝 Latest Updates")
            updates_df = get_updates(project_id=selected_id)
            for _, upd in updates_df.head(3).iterrows():
                with st.expander(f"{upd.get('update_date','')} — {upd.get('author','')} — {rag_badge_html(upd.get('rag_status',''))}"):
                    st.write(upd.get("summary", ""))
                    if upd.get("highlights"):
                        st.markdown(f"**✅ Highlights:** {upd['highlights']}")
                    if upd.get("blockers"):
                        st.markdown(f"**🚫 Blockers:** {upd['blockers']}")

            # Actions
            st.markdown("#### ✅ Open Action Items")
            act_df = get_action_items(project_id=selected_id, status_filter=["Open", "In Progress"])
            if act_df.empty:
                st.success("No open action items.")
            else:
                act_show = act_df[["title", "owner", "due_date", "priority", "status"]].copy()
                act_show.columns = ["Action", "Owner", "Due Date", "Priority", "Status"]
                def colour_act_pri(val):
                    m = {"High": "background-color:#FFE8E8;color:#C00000;font-weight:bold",
                         "Medium": "background-color:#FFF2CC;color:#7F6000", "Low": ""}
                    return m.get(val, "")
                st.dataframe(act_show.style.applymap(colour_act_pri, subset=["Priority"]),
                             use_container_width=True, hide_index=True)

# ─────────────────────────────────────────────────────────────────
# Tab 3: Add / Edit Project
# ─────────────────────────────────────────────────────────────────
with tab_edit:
    projects_df_all = get_all_projects()
    edit_opts = ["➕ Create New Project"] + projects_df_all["name"].tolist()
    edit_ids  = [None] + projects_df_all["id"].tolist()
    edit_sel  = st.selectbox("Edit existing or create new:", edit_opts, key="edit_proj_sel")
    edit_id   = edit_ids[edit_opts.index(edit_sel)]

    existing = get_project_by_id(edit_id) if edit_id else {}

    def v(key, default=""):
        return existing.get(key, default) if existing else default

    with st.form("project_form"):
        st.markdown("#### Project Information")
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Project Name *", value=v("name"))
            programme = st.text_input("Programme / Portfolio", value=v("programme"))
            owner = st.text_input("Project Manager / Owner *", value=v("owner"))
            phase = st.selectbox("Phase", ["Initiation","Planning","Execution","Closure"],
                                 index=["Initiation","Planning","Execution","Closure"].index(v("phase","Initiation")))
        with c2:
            rag_status = st.selectbox("RAG Status", ["Green","Amber","Red"],
                                      index=["Green","Amber","Red"].index(v("rag_status","Amber")))
            pct_complete = st.slider("% Complete", 0, 100, int(v("pct_complete", 0)))
            priority = st.selectbox("Priority (1=Highest)", [1,2,3,4,5],
                                    index=int(v("priority",3))-1)

        objective = st.text_area("Objective *", value=v("objective"), height=80)
        rag_rationale = st.text_input("RAG Rationale (why this status?)", value=v("rag_rationale"))
        as_is_status = st.text_area("As-Is Status (current situation)", value=v("as_is_status"), height=80)
        next_steps = st.text_area("Next Steps (one per line)", value=v("next_steps"), height=80)

        st.markdown("#### Dates & Budget")
        d1, d2, b1, b2 = st.columns(4)
        with d1:
            start_date = st.text_input("Start Date (YYYY-MM-DD)", value=v("start_date"))
        with d2:
            end_date = st.text_input("End Date (YYYY-MM-DD)", value=v("end_date"))
        with b1:
            budget_hkd = st.number_input("Budget (HK$)", min_value=0.0,
                                          value=float(v("budget_hkd", 0)), step=100000.0, format="%.0f")
        with b2:
            spend_to_date = st.number_input("Spend to Date (HK$)", min_value=0.0,
                                             value=float(v("spend_to_date", 0)), step=100000.0, format="%.0f")

        submitted = st.form_submit_button("💾 Save Project", use_container_width=True)
        if submitted:
            if not name or not owner or not objective:
                st.error("Please fill in Project Name, Owner, and Objective.")
            else:
                data = dict(
                    name=name, objective=objective, owner=owner, phase=phase,
                    rag_status=rag_status, rag_rationale=rag_rationale,
                    as_is_status=as_is_status, next_steps=next_steps,
                    start_date=start_date, end_date=end_date,
                    budget_hkd=budget_hkd, spend_to_date=spend_to_date,
                    pct_complete=pct_complete, priority=priority, programme=programme,
                )
                if edit_id:
                    data["id"] = edit_id
                new_id = upsert_project(data)
                st.success(f"✅ Project saved (ID: {new_id})")
                st.rerun()
