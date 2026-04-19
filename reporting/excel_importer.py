"""
Excel Import — project owners fill in the template and upload.
The importer matches on project name (case-insensitive), upserts project fields,
and creates a new project_update record.
"""
import io
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from models.project import upsert_project, get_all_projects
from models.update import add_update
from utils.date_utils import today_str

TEMPLATE_COLUMNS = [
    "project_name",
    "rag_status",
    "pct_complete",
    "as_is_status",
    "next_steps",
    "highlights",
    "blockers",
    "budget_hkd",
    "spend_to_date",
    "author",
]

REQUIRED_COLUMNS = {"project_name", "rag_status", "as_is_status"}

VALID_RAG = {"Red", "Amber", "Green"}


def generate_template(projects_df: pd.DataFrame) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Project Updates"

    header_fill = PatternFill("solid", fgColor="1F3864")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    instruction_fill = PatternFill("solid", fgColor="FFFACD")

    headers = TEMPLATE_COLUMNS
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header.replace("_", " ").title())
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row_idx, (_, proj) in enumerate(projects_df.iterrows(), 2):
        ws.cell(row=row_idx, column=1, value=proj.get("name", ""))
        ws.cell(row=row_idx, column=2, value=proj.get("rag_status", "Amber"))
        ws.cell(row=row_idx, column=3, value=proj.get("pct_complete", 0))
        ws.cell(row=row_idx, column=4, value=proj.get("as_is_status", ""))
        ws.cell(row=row_idx, column=5, value=proj.get("next_steps", ""))
        ws.cell(row=row_idx, column=10, value=proj.get("owner", ""))

    inst_ws = wb.create_sheet("Instructions")
    instructions = [
        ("Project Updates Template — Instructions", None),
        ("", None),
        ("1. Fill in the 'Project Updates' sheet. Do NOT rename or delete columns.", None),
        ("2. project_name: must match exactly the project name in the system.", None),
        ("3. rag_status: must be Red, Amber, or Green.", None),
        ("4. pct_complete: number from 0 to 100.", None),
        ("5. as_is_status: write a brief summary of current status (required).", None),
        ("6. next_steps: list your top 3 next actions.", None),
        ("7. highlights: what went well this period.", None),
        ("8. blockers: any issues or blockers.", None),
        ("9. budget_hkd: total project budget in HK$.", None),
        ("10. spend_to_date: cumulative spend to date in HK$.", None),
        ("11. author: your name.", None),
        ("", None),
        ("Save the file and upload it in the Reports > Import from Excel tab.", None),
    ]
    for r_idx, (text, _) in enumerate(instructions, 1):
        cell = inst_ws.cell(row=r_idx, column=1, value=text)
        if r_idx == 1:
            cell.font = Font(bold=True, size=13)
        cell.fill = instruction_fill if r_idx > 2 else PatternFill()

    inst_ws.column_dimensions["A"].width = 70

    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 30

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def import_from_excel(file_bytes: bytes) -> dict:
    """
    Returns a result dict:
      - imported: list of project names successfully processed
      - warnings: list of warning messages
      - errors: list of error messages
    """
    result = {"imported": [], "warnings": [], "errors": []}

    try:
        df = pd.read_excel(io.BytesIO(file_bytes), sheet_name="Project Updates")
    except Exception as e:
        result["errors"].append(f"Could not read Excel file: {e}")
        return result

    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        result["errors"].append(f"Missing required columns: {', '.join(missing)}")
        return result

    all_projects = get_all_projects()
    name_to_id = {str(n).lower(): int(i) for n, i in zip(all_projects["name"], all_projects["id"])}

    for idx, row in df.iterrows():
        row_num = idx + 2
        proj_name = str(row.get("project_name", "")).strip()
        if not proj_name:
            result["warnings"].append(f"Row {row_num}: Empty project_name — skipped.")
            continue

        project_id = name_to_id.get(proj_name.lower())
        if not project_id:
            result["warnings"].append(
                f"Row {row_num}: Project '{proj_name}' not found in system — skipped."
            )
            continue

        rag = str(row.get("rag_status", "")).strip().capitalize()
        if rag not in VALID_RAG:
            result["warnings"].append(
                f"Row {row_num}: Invalid rag_status '{rag}' — must be Red/Amber/Green. Skipped."
            )
            continue

        def safe_str(val) -> str:
            return "" if pd.isna(val) else str(val).strip()

        def safe_float(val) -> float | None:
            try:
                return float(val) if not pd.isna(val) else None
            except (ValueError, TypeError):
                return None

        update_data = {
            "project_id":  project_id,
            "update_date": today_str(),
            "author":      safe_str(row.get("author", "")),
            "summary":     safe_str(row.get("as_is_status", "")),
            "highlights":  safe_str(row.get("highlights", "")),
            "blockers":    safe_str(row.get("blockers", "")),
            "rag_status":  rag,
        }

        project_update = {"id": project_id, "rag_status": rag}

        pct = safe_float(row.get("pct_complete"))
        if pct is not None:
            project_update["pct_complete"] = max(0.0, min(100.0, pct))

        as_is = safe_str(row.get("as_is_status", ""))
        if as_is:
            project_update["as_is_status"] = as_is

        next_steps = safe_str(row.get("next_steps", ""))
        if next_steps:
            project_update["next_steps"] = next_steps

        budget = safe_float(row.get("budget_hkd"))
        if budget is not None:
            project_update["budget_hkd"] = budget

        spend = safe_float(row.get("spend_to_date"))
        if spend is not None:
            project_update["spend_to_date"] = spend

        try:
            upsert_project(project_update)
            add_update(update_data)
            result["imported"].append(proj_name)
        except Exception as e:
            result["errors"].append(f"Row {row_num}: Failed to import '{proj_name}': {e}")

    return result
