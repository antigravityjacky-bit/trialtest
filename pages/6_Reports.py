import streamlit as st
import pandas as pd

st.set_page_config(page_title="Reports", page_icon="📊", layout="wide")

from database.schema import initialize_database
from models.project import get_all_projects, get_risks
from models.stakeholder import get_stakeholders
from models.update import get_action_items
from models.milestone import get_milestones
from database.connection import db_session
from reporting.pptx_generator import generate_portfolio_pptx
from reporting.excel_exporter import export_to_excel
from reporting.excel_importer import generate_template, import_from_excel
from utils.date_utils import today_str

initialize_database()

st.markdown("## 📊 Reports & Data Management")

projects_df = get_all_projects()

tab_pptx, tab_excel, tab_import = st.tabs([
    "📑 PowerPoint Report", "📥 Excel Export", "📤 Import from Excel"
])

# ─────────────────────────────────────────────────────────────────
# Tab 1: PowerPoint
# ─────────────────────────────────────────────────────────────────
with tab_pptx:
    st.markdown("### 📑 Generate PowerPoint Report")
    st.caption("One-click generation of a boardroom-ready portfolio status deck.")

    pc1, pc2 = st.columns(2)
    with pc1:
        report_title  = st.text_input("Report Title",  value="Transformation Portfolio Update")
        report_author = st.text_input("Author / Prepared by", value="Transformation Office")
        report_date   = st.text_input("Report Date",   value=today_str())
    with pc2:
        st.markdown("**Select projects to include:**")
        proj_names_all = projects_df["name"].tolist()
        proj_ids_all   = [int(p["id"]) for _, p in projects_df.iterrows()]
        selected_names = st.multiselect("Projects", proj_names_all, default=proj_names_all)

    selected_ids = [proj_ids_all[proj_names_all.index(n)] for n in selected_names]

    st.markdown("**Slides that will be generated:**")
    st.markdown("""
    1. **Title Slide** — Report title, date, author
    2. **Executive Summary** — KPI tiles (Total/Green/Amber/Red) + portfolio table
    3. **RAG Portfolio Overview** — All projects in one colour-coded table
    4. **Per-Project Slides** — One slide per selected project with all 8 key items
    5. **Risk & Issue Register** — All open risks across the portfolio
    """)

    if st.button("🚀 Generate PowerPoint", type="primary", use_container_width=True):
        if not selected_ids:
            st.error("Please select at least one project.")
        else:
            with st.spinner("Generating presentation..."):
                ms_df   = get_milestones()
                act_df  = get_action_items()
                risk_df = get_risks()

                with db_session() as conn:
                    team_df = pd.read_sql_query(
                        "SELECT * FROM project_team_members", conn
                    )

                pptx_bytes = generate_portfolio_pptx(
                    projects_df=projects_df,
                    milestones_df=ms_df,
                    actions_df=act_df,
                    risks_df=risk_df,
                    team_members_df=team_df,
                    report_title=report_title,
                    author=report_author,
                    report_date=report_date,
                    selected_project_ids=selected_ids,
                )

            filename = f"Transformation_Portfolio_{report_date.replace('-','')}.pptx"
            st.download_button(
                label="⬇️ Download PowerPoint",
                data=pptx_bytes,
                file_name=filename,
                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                use_container_width=True,
            )
            st.success(f"✅ Presentation ready! {len(selected_ids)} project slides generated.")

# ─────────────────────────────────────────────────────────────────
# Tab 2: Excel Export
# ─────────────────────────────────────────────────────────────────
with tab_excel:
    st.markdown("### 📥 Export Data to Excel")
    st.caption("Download all portfolio data as a multi-sheet workbook.")

    ec1, ec2 = st.columns(2)
    with ec1:
        include_projects     = st.checkbox("Projects", value=True)
        include_milestones   = st.checkbox("Milestones", value=True)
        include_stakeholders = st.checkbox("Stakeholders", value=True)
    with ec2:
        include_actions = st.checkbox("Action Items", value=True)
        include_risks   = st.checkbox("Risks & Issues", value=True)

    if st.button("⬇️ Export to Excel", type="primary", use_container_width=True):
        with st.spinner("Preparing Excel workbook..."):
            exp_cols = ["name", "programme", "phase", "rag_status", "pct_complete",
                        "owner", "start_date", "end_date", "budget_hkd", "spend_to_date",
                        "objective", "as_is_status", "next_steps"]
            p_df   = projects_df[[c for c in exp_cols if c in projects_df.columns]] if include_projects else pd.DataFrame()

            ms_df   = get_milestones()[["project_name","name","due_date","status","owner","description"]] if include_milestones else pd.DataFrame()
            sh_df_e = get_stakeholders()[["name","role","department","email","phone","engagement_level",
                                          "communication_frequency","last_contact_date","projects"]] if include_stakeholders else pd.DataFrame()
            act_df  = get_action_items()[["project_name","title","owner","due_date","status","priority","description"]] if include_actions else pd.DataFrame()
            r_df    = get_risks()[["project_name","title","type","probability","impact","status","mitigation","owner"]] if include_risks else pd.DataFrame()

            excel_bytes = export_to_excel(p_df, ms_df, sh_df_e, act_df, r_df)

        filename = f"Transformation_Portfolio_Data_{today_str().replace('-','')}.xlsx"
        st.download_button(
            label="⬇️ Download Excel",
            data=excel_bytes,
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
        st.success("✅ Excel workbook ready!")

# ─────────────────────────────────────────────────────────────────
# Tab 3: Import from Excel
# ─────────────────────────────────────────────────────────────────
with tab_import:
    st.markdown("### 📤 Import Project Updates from Excel")
    st.markdown("""
    **How it works:**
    1. Download the template below
    2. Share with project owners — they fill in their status update (one row per project)
    3. Collect the completed files and upload them here
    4. The dashboard refreshes automatically with the latest data
    """)

    ic1, ic2 = st.columns(2)
    with ic1:
        st.markdown("#### Step 1 — Download Template")
        template_bytes = generate_template(projects_df)
        st.download_button(
            label="⬇️ Download Excel Template",
            data=template_bytes,
            file_name="project_update_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
        st.caption("The template is pre-filled with current project names and data. "
                   "Project owners only need to update the status columns.")

    with ic2:
        st.markdown("#### Step 2 — Upload Completed Template")
        uploaded = st.file_uploader(
            "Upload completed Excel file",
            type=["xlsx", "xls"],
            key="import_uploader",
        )

        if uploaded:
            st.info(f"File received: **{uploaded.name}**")
            if st.button("🚀 Import Data", type="primary", use_container_width=True):
                with st.spinner("Processing..."):
                    result = import_from_excel(uploaded.read())

                if result["imported"]:
                    st.success(f"✅ Successfully imported {len(result['imported'])} project(s): "
                               f"{', '.join(result['imported'])}")
                if result["warnings"]:
                    for w in result["warnings"]:
                        st.warning(w)
                if result["errors"]:
                    for e in result["errors"]:
                        st.error(e)
                if not result["imported"] and not result["errors"]:
                    st.warning("No projects were imported. Check the file format.")

    st.markdown("---")
    st.markdown("#### Template Column Reference")
    st.dataframe(pd.DataFrame([
        {"Column":        "project_name",   "Required": "✅",  "Description": "Must match project name exactly (case-insensitive)"},
        {"Column":        "rag_status",     "Required": "✅",  "Description": "Red, Amber, or Green"},
        {"Column":        "pct_complete",   "Required": "❌",  "Description": "Number 0–100"},
        {"Column":        "as_is_status",   "Required": "✅",  "Description": "Current status narrative"},
        {"Column":        "next_steps",     "Required": "❌",  "Description": "Top 3 next actions (one per line)"},
        {"Column":        "highlights",     "Required": "❌",  "Description": "What went well this period"},
        {"Column":        "blockers",       "Required": "❌",  "Description": "Current blockers or issues"},
        {"Column":        "budget_hkd",     "Required": "❌",  "Description": "Total budget in HK$"},
        {"Column":        "spend_to_date",  "Required": "❌",  "Description": "Cumulative spend in HK$"},
        {"Column":        "author",         "Required": "❌",  "Description": "Your name"},
    ]), use_container_width=True, hide_index=True)
