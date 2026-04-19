"""
PowerPoint report generator.
Produces a widescreen (16:9) portfolio update presentation.
"""
import io
import datetime
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

_W = Inches(13.33)
_H = Inches(7.5)

_DARK_BLUE  = RGBColor(0x1F, 0x38, 0x64)
_MID_BLUE   = RGBColor(0x27, 0x5B, 0x9C)
_LIGHT_GREY = RGBColor(0xF2, 0xF2, 0xF2)
_WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
_BLACK      = RGBColor(0x00, 0x00, 0x00)

_RAG_RGB = {
    "Green": RGBColor(0x00, 0xB0, 0x50),
    "Amber": RGBColor(0xFF, 0xC0, 0x00),
    "Red":   RGBColor(0xFF, 0x00, 0x00),
}


def _blank_slide(prs):
    blank_layout = prs.slide_layouts[6]
    return prs.slides.add_slide(blank_layout)


def _add_text(slide, text, left, top, width, height,
              size=14, bold=False, colour=None, align=PP_ALIGN.LEFT,
              wrap=True, italic=False):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = str(text) if text is not None else ""
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = colour if colour else _BLACK
    return txBox


def _add_rect(slide, left, top, width, height, fill_colour, line_colour=None):
    shape = slide.shapes.add_shape(1, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_colour
    if line_colour:
        shape.line.color.rgb = line_colour
    else:
        shape.line.fill.background()
    return shape


def _header_bar(slide, title_text, rag_status=None):
    _add_rect(slide, 0, 0, _W, Inches(0.9), _DARK_BLUE)
    _add_text(slide, title_text,
              Inches(0.2), Inches(0.1), Inches(10), Inches(0.7),
              size=22, bold=True, colour=_WHITE)
    if rag_status and rag_status in _RAG_RGB:
        rag_colour = _RAG_RGB[rag_status]
        _add_rect(slide, Inches(11.5), Inches(0.15), Inches(1.6), Inches(0.6), rag_colour)
        txt_colour = _WHITE if rag_status != "Amber" else RGBColor(0x33, 0x33, 0x33)
        _add_text(slide, f"● {rag_status}",
                  Inches(11.5), Inches(0.15), Inches(1.6), Inches(0.6),
                  size=14, bold=True, colour=txt_colour, align=PP_ALIGN.CENTER)


def _footer(slide, left_text="", right_text=""):
    _add_rect(slide, 0, Inches(7.2), _W, Inches(0.3), _DARK_BLUE)
    if left_text:
        _add_text(slide, left_text, Inches(0.2), Inches(7.2), Inches(8), Inches(0.3),
                  size=9, colour=_WHITE)
    if right_text:
        _add_text(slide, right_text, Inches(9), Inches(7.2), Inches(4), Inches(0.3),
                  size=9, colour=_WHITE, align=PP_ALIGN.RIGHT)


def _add_table(slide, left, top, width, height, data: list[list], headers: list,
               rag_col_idx: int = None, font_size: int = 10):
    rows = len(data) + 1
    cols = len(headers)
    if rows < 2 or cols < 1:
        return
    tbl = slide.shapes.add_table(rows, cols, left, top, width, height).table
    col_width = width // cols
    for c in range(cols):
        tbl.columns[c].width = col_width

    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.text = str(h)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _DARK_BLUE
        tf = cell.text_frame.paragraphs[0]
        tf.alignment = PP_ALIGN.CENTER
        run = tf.runs[0] if tf.runs else tf.add_run()
        run.font.size = Pt(font_size)
        run.font.bold = True
        run.font.color.rgb = _WHITE

    for r_idx, row in enumerate(data, 1):
        bg = _LIGHT_GREY if r_idx % 2 == 0 else _WHITE
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.text = str(val) if val is not None else ""
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            tf = cell.text_frame.paragraphs[0]
            run = tf.runs[0] if tf.runs else tf.add_run()
            run.font.size = Pt(font_size)
            run.font.color.rgb = _BLACK
            if rag_col_idx is not None and c_idx == rag_col_idx:
                rag_colour = _RAG_RGB.get(str(val))
                if rag_colour:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = rag_colour
                    run.font.bold = True
                    run.font.color.rgb = _WHITE if str(val) != "Amber" else RGBColor(0x33, 0x33, 0x33)


def _title_slide(prs, report_title, author, report_date):
    slide = _blank_slide(prs)
    _add_rect(slide, 0, 0, _W, Inches(3.5), _DARK_BLUE)
    _add_text(slide, report_title,
              Inches(1), Inches(0.8), Inches(11), Inches(1.5),
              size=32, bold=True, colour=_WHITE, align=PP_ALIGN.CENTER)
    _add_text(slide, f"Portfolio Status Report  ·  {report_date}",
              Inches(1), Inches(2.5), Inches(11), Inches(0.7),
              size=16, colour=RGBColor(0xBD, 0xD7, 0xEE), align=PP_ALIGN.CENTER)
    _add_text(slide, author,
              Inches(1), Inches(3.8), Inches(11), Inches(0.6),
              size=13, colour=_BLACK, align=PP_ALIGN.CENTER, italic=True)
    _add_text(slide, "CONFIDENTIAL — For Internal Use Only",
              Inches(1), Inches(6.9), Inches(11), Inches(0.4),
              size=10, colour=RGBColor(0x99, 0x99, 0x99), align=PP_ALIGN.CENTER)


def _exec_summary_slide(prs, projects_df, actions_df):
    slide = _blank_slide(prs)
    _header_bar(slide, "Executive Summary")

    total  = len(projects_df)
    red    = int((projects_df["rag_status"] == "Red").sum())
    amber  = int((projects_df["rag_status"] == "Amber").sum())
    green  = int((projects_df["rag_status"] == "Green").sum())
    overdue_actions = int(
        actions_df[actions_df["status"].isin(["Open", "In Progress"])]["is_overdue"].sum()
    ) if "is_overdue" in actions_df.columns else 0

    kpis = [
        (str(total),  "Total Projects",     _MID_BLUE),
        (str(green),  "On Track (Green)",   _RAG_RGB["Green"]),
        (str(amber),  "At Risk (Amber)",    _RAG_RGB["Amber"]),
        (str(red),    "Critical (Red)",     _RAG_RGB["Red"]),
    ]
    for i, (val, label, colour) in enumerate(kpis):
        x = Inches(0.3 + i * 3.2)
        _add_rect(slide, x, Inches(1.0), Inches(3.0), Inches(1.4), colour)
        _add_text(slide, val,  x, Inches(1.1), Inches(3.0), Inches(0.7),
                  size=36, bold=True, colour=_WHITE, align=PP_ALIGN.CENTER)
        _add_text(slide, label, x, Inches(1.8), Inches(3.0), Inches(0.5),
                  size=11, colour=_WHITE, align=PP_ALIGN.CENTER)

    _add_text(slide, f"Overdue Actions: {overdue_actions}",
              Inches(0.3), Inches(2.6), Inches(5), Inches(0.4),
              size=12, bold=True, colour=_RAG_RGB["Red"] if overdue_actions > 0 else _BLACK)

    _add_text(slide, "Portfolio Summary",
              Inches(0.3), Inches(3.1), Inches(12.7), Inches(0.35),
              size=13, bold=True, colour=_DARK_BLUE)

    rows = []
    for _, p in projects_df.head(8).iterrows():
        rows.append([
            p.get("name", ""), p.get("programme", ""), p.get("phase", ""),
            p.get("rag_status", ""), f"{p.get('pct_complete', 0):.0f}%", p.get("owner", "")
        ])
    if rows:
        _add_table(slide,
                   Inches(0.3), Inches(3.5), Inches(12.7), Inches(3.5),
                   rows,
                   ["Project", "Programme", "Phase", "RAG", "% Done", "Owner"],
                   rag_col_idx=3, font_size=9)

    _footer(slide, f"Generated {datetime.date.today():%d %b %Y}", "Transformation Office")


def _rag_heatmap_slide(prs, projects_df):
    slide = _blank_slide(prs)
    _header_bar(slide, "Portfolio RAG Status Overview")
    rows = []
    for _, p in projects_df.iterrows():
        rows.append([
            p.get("name", ""), p.get("programme", ""), p.get("phase", ""),
            p.get("rag_status", ""), f"{p.get('pct_complete', 0):.0f}%",
            f"HK${p.get('budget_hkd', 0):,.0f}", p.get("owner", ""),
        ])
    _add_table(slide,
               Inches(0.3), Inches(1.0), Inches(12.7), Inches(6.0),
               rows,
               ["Project Name", "Programme", "Phase", "RAG Status", "% Complete", "Budget (HK$)", "Owner"],
               rag_col_idx=3, font_size=10)
    _footer(slide, f"Generated {datetime.date.today():%d %b %Y}")


def _project_slide(prs, project: dict, milestones_df: pd.DataFrame, actions_df: pd.DataFrame,
                   team_df: pd.DataFrame, risks_df: pd.DataFrame):
    slide = _blank_slide(prs)
    name = project.get("name", "")
    rag = project.get("rag_status", "Amber")
    _header_bar(slide, name, rag)

    # Left column
    _add_text(slide, "Objective", Inches(0.3), Inches(1.0), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    _add_text(slide, project.get("objective", "—"), Inches(0.3), Inches(1.3), Inches(6.3), Inches(0.7),
              size=10, colour=_BLACK)

    _add_text(slide, "Team Members", Inches(0.3), Inches(2.1), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    team_text = "  ·  ".join(
        f"{r['name']} ({r['role']})" for _, r in team_df.iterrows()
    ) if not team_df.empty else project.get("owner", "—")
    _add_text(slide, team_text, Inches(0.3), Inches(2.4), Inches(6.3), Inches(0.5),
              size=9, colour=_BLACK)

    _add_text(slide, "Timeline & Progress", Inches(0.3), Inches(3.0), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    start = project.get("start_date", "")
    end   = project.get("end_date", "")
    pct   = project.get("pct_complete", 0)
    phase = project.get("phase", "")
    _add_text(slide, f"{start} → {end}  |  Phase: {phase}  |  {pct:.0f}% Complete",
              Inches(0.3), Inches(3.3), Inches(6.3), Inches(0.4),
              size=10, colour=_BLACK)
    bar_total = Inches(6.0)
    bar_done  = int(bar_total * pct / 100)
    _add_rect(slide, Inches(0.3), Inches(3.75), bar_total, Inches(0.18), _LIGHT_GREY)
    if bar_done > 0:
        _add_rect(slide, Inches(0.3), Inches(3.75), bar_done, Inches(0.18), _RAG_RGB.get(rag, _MID_BLUE))

    _add_text(slide, "As-Is Status", Inches(0.3), Inches(4.0), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    _add_text(slide, project.get("as_is_status", "—"), Inches(0.3), Inches(4.3), Inches(6.3), Inches(0.8),
              size=9, colour=_BLACK)

    _add_text(slide, "Next Steps", Inches(0.3), Inches(5.2), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    next_steps = project.get("next_steps", "—")
    _add_text(slide, next_steps, Inches(0.3), Inches(5.5), Inches(6.3), Inches(1.4),
              size=9, colour=_BLACK)

    # Right column
    _add_text(slide, "Upcoming Milestones", Inches(6.8), Inches(1.0), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    ms_rows = []
    for _, m in milestones_df[milestones_df["status"] != "Complete"].head(4).iterrows():
        ms_rows.append([m.get("due_date", ""), m.get("name", ""), m.get("status", "")])
    if ms_rows:
        _add_table(slide, Inches(6.8), Inches(1.3), Inches(6.3), Inches(1.5),
                   ms_rows, ["Due Date", "Milestone", "Status"], font_size=9)
    else:
        _add_text(slide, "No upcoming milestones.", Inches(6.8), Inches(1.3), Inches(6.3), Inches(0.4),
                  size=9, italic=True)

    _add_text(slide, "Top Risks", Inches(6.8), Inches(2.95), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    risk_rows = []
    for _, r in risks_df[risks_df["status"] == "Open"].head(3).iterrows():
        risk_rows.append([r.get("title", ""), r.get("probability", ""), r.get("impact", "")])
    if risk_rows:
        _add_table(slide, Inches(6.8), Inches(3.25), Inches(6.3), Inches(1.2),
                   risk_rows, ["Risk", "Probability", "Impact"], font_size=9)
    else:
        _add_text(slide, "No open risks.", Inches(6.8), Inches(3.25), Inches(6.3), Inches(0.4),
                  size=9, italic=True)

    _add_text(slide, "Budget (HK$)", Inches(6.8), Inches(4.55), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    budget = project.get("budget_hkd", 0)
    spend  = project.get("spend_to_date", 0)
    pct_spend = (spend / budget * 100) if budget > 0 else 0
    _add_text(slide, f"Budget: HK${budget:,.0f}  |  Spend: HK${spend:,.0f}  ({pct_spend:.0f}%)",
              Inches(6.8), Inches(4.85), Inches(6.3), Inches(0.4),
              size=10, colour=_BLACK)

    _add_text(slide, "Open Actions", Inches(6.8), Inches(5.35), Inches(6.3), Inches(0.3),
              size=10, bold=True, colour=_DARK_BLUE)
    open_actions = actions_df[actions_df["status"].isin(["Open", "In Progress"])]
    act_rows = []
    for _, a in open_actions.head(4).iterrows():
        act_rows.append([a.get("title", ""), a.get("owner", ""), a.get("due_date", ""), a.get("status", "")])
    if act_rows:
        _add_table(slide, Inches(6.8), Inches(5.65), Inches(6.3), Inches(1.3),
                   act_rows, ["Action", "Owner", "Due", "Status"], font_size=8)
    else:
        _add_text(slide, "No open actions.", Inches(6.8), Inches(5.65), Inches(6.3), Inches(0.4),
                  size=9, italic=True)

    _footer(slide,
            f"Last updated: {project.get('updated_at', '')[:10]}  |  Owner: {project.get('owner', '')}",
            "Confidential")


def _risks_slide(prs, risks_df: pd.DataFrame):
    slide = _blank_slide(prs)
    _header_bar(slide, "Risk & Issue Register")
    rows = []
    for _, r in risks_df[risks_df["status"] == "Open"].iterrows():
        rows.append([
            r.get("project_name", ""), r.get("title", ""), r.get("type", ""),
            r.get("probability", ""), r.get("impact", ""),
            r.get("mitigation", "")[:60] + "..." if len(str(r.get("mitigation", ""))) > 60 else r.get("mitigation", ""),
            r.get("owner", ""),
        ])
    if rows:
        _add_table(slide, Inches(0.3), Inches(1.0), Inches(12.7), Inches(6.0),
                   rows,
                   ["Project", "Risk/Issue", "Type", "Probability", "Impact", "Mitigation", "Owner"],
                   font_size=9)
    else:
        _add_text(slide, "No open risks or issues.", Inches(0.5), Inches(2.0), Inches(12), Inches(1.0),
                  size=16, italic=True)
    _footer(slide, f"Generated {datetime.date.today():%d %b %Y}")


def generate_portfolio_pptx(
    projects_df: pd.DataFrame,
    milestones_df: pd.DataFrame,
    actions_df: pd.DataFrame,
    risks_df: pd.DataFrame,
    team_members_df: pd.DataFrame,
    report_title: str = "Transformation Portfolio Update",
    author: str = "Transformation Office",
    report_date: str = None,
    selected_project_ids: list = None,
) -> bytes:
    report_date = report_date or datetime.date.today().strftime("%d %B %Y")

    prs = Presentation()
    prs.slide_width  = _W
    prs.slide_height = _H

    if selected_project_ids:
        projects_df = projects_df[projects_df["id"].isin(selected_project_ids)]

    if "is_overdue" not in actions_df.columns:
        actions_df = actions_df.copy()
        import datetime as dt
        actions_df["is_overdue"] = (
            actions_df["due_date"].apply(
                lambda d: bool(d) and d < dt.date.today().isoformat()
            ) & actions_df["status"].isin(["Open", "In Progress"])
        )

    _title_slide(prs, report_title, author, report_date)
    _exec_summary_slide(prs, projects_df, actions_df)
    _rag_heatmap_slide(prs, projects_df)

    for _, project in projects_df.iterrows():
        pid = project["id"]
        _project_slide(
            prs, dict(project),
            milestones_df[milestones_df["project_id"] == pid],
            actions_df[actions_df["project_id"] == pid] if "project_id" in actions_df.columns else pd.DataFrame(),
            team_members_df[team_members_df["project_id"] == pid] if not team_members_df.empty else pd.DataFrame(),
            risks_df[risks_df["project_id"] == pid] if not risks_df.empty else pd.DataFrame(),
        )

    _risks_slide(prs, risks_df)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
