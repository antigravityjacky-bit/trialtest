import io
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


_RAG_FILLS = {
    "Green": PatternFill("solid", fgColor="00B050"),
    "Amber": PatternFill("solid", fgColor="FFC000"),
    "Red":   PatternFill("solid", fgColor="FF0000"),
}

_HEADER_FILL = PatternFill("solid", fgColor="1F3864")
_HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
_THIN = Side(style="thin", color="CCCCCC")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _write_sheet(ws, df: pd.DataFrame, rag_col: str = None):
    headers = list(df.columns)
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header.replace("_", " ").title())
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _BORDER

    for row_idx, row in enumerate(df.itertuples(index=False), 2):
        for col_idx, value in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = _BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if rag_col and headers[col_idx - 1].lower() == rag_col.lower():
                fill = _RAG_FILLS.get(str(value))
                if fill:
                    cell.fill = fill
                    cell.font = Font(
                        bold=True,
                        color="FFFFFF" if str(value) != "Amber" else "333333"
                    )
        if row_idx % 2 == 0:
            for col_idx in range(1, len(headers) + 1):
                c = ws.cell(row=row_idx, column=col_idx)
                if not c.fill or c.fill.fgColor.rgb in ("00000000", "FFFFFFFF"):
                    c.fill = PatternFill("solid", fgColor="F2F2F2")

    for col_idx in range(1, len(headers) + 1):
        max_len = max(
            len(str(ws.cell(row=r, column=col_idx).value or ""))
            for r in range(1, ws.max_row + 1)
        )
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 2, 12), 50)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def export_to_excel(
    projects_df: pd.DataFrame,
    milestones_df: pd.DataFrame,
    stakeholders_df: pd.DataFrame,
    actions_df: pd.DataFrame,
    risks_df: pd.DataFrame,
) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)

    sheets = [
        ("Projects",     projects_df,     "rag_status"),
        ("Milestones",   milestones_df,   "status"),
        ("Stakeholders", stakeholders_df, None),
        ("Actions",      actions_df,      None),
        ("Risks",        risks_df,        None),
    ]

    for sheet_name, df, rag_col in sheets:
        ws = wb.create_sheet(sheet_name)
        _write_sheet(ws, df, rag_col)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
