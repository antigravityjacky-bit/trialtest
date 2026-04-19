import streamlit as st
import pandas as pd

st.set_page_config(page_title="Stakeholders", page_icon="👥", layout="wide")

from database.schema import initialize_database
from models.stakeholder import (get_stakeholders, get_stakeholder_by_id,
                                 get_communication_log, get_project_links,
                                 upsert_stakeholder, set_project_links, log_contact)
from models.project import get_all_projects
from utils.date_utils import today_str, format_date

initialize_database()

st.markdown("""
<style>
.overdue-row { color: #C00000; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

st.markdown("## 👥 Stakeholder Management")

tab_list, tab_edit, tab_log, tab_matrix = st.tabs([
    "📋 Contact List", "✏️ Add / Edit", "📓 Communication Log", "🗺️ Engagement Matrix"
])

projects_df = get_all_projects()
project_options = {p["id"]: p["name"] for _, p in projects_df.iterrows()}

# ─────────────────────────────────────────────────────────────────
# Tab 1: Contact List
# ─────────────────────────────────────────────────────────────────
with tab_list:
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        eng_opts = ["All", "Decision Maker", "Sponsor", "Workstream Lead", "Informed"]
        eng_filter = st.selectbox("Engagement Level", eng_opts)
    with col_f2:
        freq_opts = ["All", "Weekly", "Fortnightly", "Monthly", "Ad Hoc"]
        freq_filter = st.selectbox("Contact Frequency", freq_opts)
    with col_f3:
        overdue_only = st.checkbox("Show overdue contacts only", value=False)

    sh_df = get_stakeholders()
    if eng_filter != "All":
        sh_df = sh_df[sh_df["engagement_level"] == eng_filter]
    if freq_filter != "All":
        sh_df = sh_df[sh_df["communication_frequency"] == freq_filter]
    if overdue_only:
        sh_df = sh_df[sh_df["is_overdue"] == True]

    st.markdown(f"**{len(sh_df)} stakeholders** matching filters")

    for _, row in sh_df.iterrows():
        is_overdue = row.get("is_overdue", False)
        days = row.get("days_since_contact", 999)
        border_colour = "#C00000" if is_overdue else "#ddd"
        bg = "#FFF8F8" if is_overdue else "#FAFAFA"

        with st.container():
            st.markdown(
                f'<div style="border:1px solid {border_colour};border-radius:8px;padding:14px;background:{bg};margin-bottom:10px">',
                unsafe_allow_html=True,
            )
            c1, c2, c3, c4, c5 = st.columns([2, 1.5, 1.5, 1.5, 1.5])
            with c1:
                st.markdown(f"**{row['name']}**")
                st.caption(f"{row.get('role','')} · {row.get('department','')}")
                if row.get("email"):
                    st.caption(f"✉️ {row['email']}")
            with c2:
                st.caption(f"**Level:** {row.get('engagement_level','')}")
                st.caption(f"**Frequency:** {row.get('communication_frequency','')}")
            with c3:
                st.caption(f"**Last Contact:** {format_date(row.get('last_contact_date'))}")
                colour = "color:#C00000;font-weight:bold" if days > 30 else "color:#BF8F00" if days > 14 else "color:#375623"
                st.markdown(f'<span style="{colour}">{days} days ago</span>', unsafe_allow_html=True)
            with c4:
                st.caption(f"**Projects:**")
                st.caption(row.get("projects", "—") or "—")
            with c5:
                if st.button("📞 Log Contact", key=f"log_{row['id']}"):
                    st.session_state[f"log_modal_{row['id']}"] = True

            if st.session_state.get(f"log_modal_{row['id']}", False):
                with st.form(key=f"log_form_{row['id']}"):
                    st.markdown("**Log a contact with this stakeholder**")
                    lc1, lc2 = st.columns(2)
                    with lc1:
                        contact_date = st.text_input("Date (YYYY-MM-DD)", value=today_str(),
                                                     key=f"ldate_{row['id']}")
                        method = st.selectbox("Method", ["Meeting","Teams","Call","Email","Workshop"],
                                              key=f"lmethod_{row['id']}")
                    with lc2:
                        proj_sel_opts = ["(None)"] + [p["name"] for _, p in projects_df.iterrows()]
                        proj_sel = st.selectbox("Related Project", proj_sel_opts,
                                                key=f"lproj_{row['id']}")
                        logged_by = st.text_input("Your name", key=f"lby_{row['id']}")
                    summary   = st.text_area("Summary", key=f"lsummary_{row['id']}")
                    follow_up = st.text_input("Follow-up required?", key=f"lfollowup_{row['id']}")
                    c_submit, c_cancel = st.columns(2)
                    with c_submit:
                        if st.form_submit_button("✅ Save"):
                            proj_id_map = {p["name"]: p["id"] for _, p in projects_df.iterrows()}
                            pid = proj_id_map.get(proj_sel)
                            log_contact(int(row["id"]), pid, contact_date, method,
                                        summary, follow_up, logged_by)
                            st.session_state[f"log_modal_{row['id']}"] = False
                            st.success("Contact logged!")
                            st.rerun()
                    with c_cancel:
                        if st.form_submit_button("Cancel"):
                            st.session_state[f"log_modal_{row['id']}"] = False
                            st.rerun()

            st.markdown("</div>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────
# Tab 2: Add / Edit Stakeholder
# ─────────────────────────────────────────────────────────────────
with tab_edit:
    sh_all = get_stakeholders()
    sh_opts = ["➕ Add New Stakeholder"] + sh_all["name"].tolist()
    sh_ids  = [None] + sh_all["id"].tolist()
    sh_sel  = st.selectbox("Edit existing or create new:", sh_opts, key="sh_edit_sel")
    sh_id   = sh_ids[sh_opts.index(sh_sel)]

    ex = get_stakeholder_by_id(sh_id) if sh_id else {}
    def v(k, d=""):
        return ex.get(k, d) if ex else d

    with st.form("sh_form"):
        r1c1, r1c2 = st.columns(2)
        with r1c1:
            name  = st.text_input("Full Name *", value=v("name"))
            role  = st.text_input("Role / Title", value=v("role"))
            dept  = st.text_input("Department", value=v("department"))
        with r1c2:
            email = st.text_input("Email", value=v("email"))
            phone = st.text_input("Phone", value=v("phone"))
            notes = st.text_input("Notes", value=v("notes"))

        r2c1, r2c2, r2c3 = st.columns(3)
        eng_levels = ["Decision Maker", "Sponsor", "Workstream Lead", "Informed"]
        freqs      = ["Weekly", "Fortnightly", "Monthly", "Ad Hoc"]
        with r2c1:
            eng_level = st.selectbox("Engagement Level", eng_levels,
                                     index=eng_levels.index(v("engagement_level","Informed")))
        with r2c2:
            comm_freq = st.selectbox("Contact Frequency", freqs,
                                     index=freqs.index(v("communication_frequency","Monthly")))
        with r2c3:
            last_contact = st.text_input("Last Contact Date (YYYY-MM-DD)", value=v("last_contact_date"))

        linked_project_ids = get_project_links(sh_id) if sh_id else []
        all_proj_names = [p["name"] for _, p in projects_df.iterrows()]
        all_proj_ids   = [int(p["id"]) for _, p in projects_df.iterrows()]
        default_linked = [all_proj_names[i] for i, pid in enumerate(all_proj_ids) if pid in linked_project_ids]
        linked_names   = st.multiselect("Associated Projects", all_proj_names, default=default_linked)

        if st.form_submit_button("💾 Save Stakeholder", use_container_width=True):
            if not name:
                st.error("Name is required.")
            else:
                data = dict(name=name, role=role, department=dept, email=email,
                            phone=phone, engagement_level=eng_level,
                            communication_frequency=comm_freq,
                            last_contact_date=last_contact, notes=notes)
                if sh_id:
                    data["id"] = sh_id
                new_id = upsert_stakeholder(data)
                name_to_id = {p["name"]: int(p["id"]) for _, p in projects_df.iterrows()}
                set_project_links(new_id, [name_to_id[n] for n in linked_names if n in name_to_id])
                st.success(f"✅ Stakeholder saved (ID: {new_id})")
                st.rerun()

# ─────────────────────────────────────────────────────────────────
# Tab 3: Communication Log
# ─────────────────────────────────────────────────────────────────
with tab_log:
    lc1, lc2 = st.columns(2)
    sh_all2 = get_stakeholders()
    with lc1:
        sh_filter_opts = ["All Stakeholders"] + sh_all2["name"].tolist()
        sh_filter_ids  = [None] + sh_all2["id"].tolist()
        sh_filter_sel  = st.selectbox("Filter by Stakeholder", sh_filter_opts, key="log_sh_filter")
        sh_filter_id   = sh_filter_ids[sh_filter_opts.index(sh_filter_sel)]
    with lc2:
        proj_filter_opts = ["All Projects"] + [p["name"] for _, p in projects_df.iterrows()]
        proj_filter_ids  = [None] + [int(p["id"]) for _, p in projects_df.iterrows()]
        proj_filter_sel  = st.selectbox("Filter by Project", proj_filter_opts, key="log_proj_filter")
        proj_filter_id   = proj_filter_ids[proj_filter_opts.index(proj_filter_sel)]

    log_df = get_communication_log(stakeholder_id=sh_filter_id, project_id=proj_filter_id)
    if log_df.empty:
        st.info("No communication log entries found.")
    else:
        show_cols = ["contact_date", "stakeholder_name", "project_name", "method", "summary", "follow_up", "logged_by"]
        avail = [c for c in show_cols if c in log_df.columns]
        log_show = log_df[avail].copy()
        log_show.columns = [c.replace("_", " ").title() for c in avail]
        st.dataframe(log_show, use_container_width=True, hide_index=True)

# ─────────────────────────────────────────────────────────────────
# Tab 4: Engagement Matrix
# ─────────────────────────────────────────────────────────────────
with tab_matrix:
    import plotly.graph_objects as go

    sh_matrix = get_stakeholders()
    if sh_matrix.empty or projects_df.empty:
        st.info("Add stakeholders and link them to projects to see the engagement matrix.")
    else:
        from database.connection import db_session
        with db_session() as conn:
            links = conn.execute("""
                SELECT spl.stakeholder_id, spl.project_id, s.engagement_level
                FROM stakeholder_project_links spl
                JOIN stakeholders s ON s.id = spl.stakeholder_id
            """).fetchall()

        level_score = {"Decision Maker": 4, "Sponsor": 3, "Workstream Lead": 2, "Informed": 1}

        sh_names  = sh_matrix["name"].tolist()
        proj_names_m = projects_df["name"].tolist()

        z = [[0] * len(proj_names_m) for _ in sh_names]
        text_m = [[""] * len(proj_names_m) for _ in sh_names]

        sh_id_to_idx = {int(sid): i for i, sid in enumerate(sh_matrix["id"])}
        proj_id_to_idx = {int(pid): i for i, pid in enumerate(projects_df["id"])}

        for link in links:
            s_idx = sh_id_to_idx.get(link[0])
            p_idx = proj_id_to_idx.get(link[1])
            if s_idx is not None and p_idx is not None:
                z[s_idx][p_idx] = level_score.get(link[2], 1)
                text_m[s_idx][p_idx] = link[2][:3] if link[2] else ""

        fig = go.Figure(go.Heatmap(
            z=z,
            x=[n[:20] for n in proj_names_m],
            y=sh_names,
            text=text_m,
            texttemplate="%{text}",
            colorscale=[[0,"#F2F2F2"],[0.25,"#DAE8FC"],[0.5,"#FFF2CC"],[0.75,"#FFE8E8"],[1.0,"#C00000"]],
            showscale=False,
            hovertemplate="Stakeholder: %{y}<br>Project: %{x}<br>Level: %{text}<extra></extra>",
        ))
        fig.update_layout(
            title="Stakeholder Engagement Matrix",
            height=max(400, len(sh_names) * 35 + 100),
            margin=dict(t=50, b=60, l=150, r=20),
            xaxis=dict(side="top"),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption("DM = Decision Maker · Spo = Sponsor · Wor = Workstream Lead · Inf = Informed")
