import pandas as pd

RAG_COLOURS = {
    "Green": {
        "hex":    "#00B050",
        "emoji":  "🟢",
        "label":  "On Track",
        "bg_css": "background-color:#00B050;color:white;padding:2px 8px;border-radius:4px;font-weight:bold",
    },
    "Amber": {
        "hex":    "#FFC000",
        "emoji":  "🟡",
        "label":  "At Risk",
        "bg_css": "background-color:#FFC000;color:#333;padding:2px 8px;border-radius:4px;font-weight:bold",
    },
    "Red": {
        "hex":    "#FF0000",
        "emoji":  "🔴",
        "label":  "Critical",
        "bg_css": "background-color:#FF0000;color:white;padding:2px 8px;border-radius:4px;font-weight:bold",
    },
}

RISK_RATING = {
    ("High", "High"):     ("Critical", "#FF0000"),
    ("High", "Medium"):   ("High",     "#FF6600"),
    ("Medium", "High"):   ("High",     "#FF6600"),
    ("High", "Low"):      ("Medium",   "#FFC000"),
    ("Medium", "Medium"): ("Medium",   "#FFC000"),
    ("Low", "High"):      ("Medium",   "#FFC000"),
    ("Medium", "Low"):    ("Low",      "#00B050"),
    ("Low", "Medium"):    ("Low",      "#00B050"),
    ("Low", "Low"):       ("Low",      "#00B050"),
}


def rag_badge_html(status: str) -> str:
    info = RAG_COLOURS.get(status, RAG_COLOURS["Amber"])
    return f'<span style="{info["bg_css"]}">{info["emoji"]} {status}</span>'


def compute_risk_rating(probability: str, impact: str) -> str:
    return RISK_RATING.get((probability, impact), ("Unknown", "#999"))[0]


def style_rag_df(df: pd.DataFrame, rag_col: str = "rag_status") -> pd.DataFrame.style:
    def highlight(row):
        colour = RAG_COLOURS.get(row.get(rag_col, ""), {}).get("hex", "")
        if not colour:
            return [""] * len(row)
        styles = [""] * len(row)
        if rag_col in row.index:
            idx = row.index.get_loc(rag_col)
            styles[idx] = f"background-color:{colour};color:{'white' if row[rag_col]!='Amber' else '#333'};font-weight:bold"
        return styles
    return df.style.apply(highlight, axis=1)
