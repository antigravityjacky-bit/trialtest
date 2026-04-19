import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from utils.rag_logic import RAG_COLOURS


def rag_donut(df: pd.DataFrame) -> go.Figure:
    counts = df["rag_status"].value_counts().reset_index()
    counts.columns = ["status", "count"]
    order = ["Red", "Amber", "Green"]
    counts["status"] = pd.Categorical(counts["status"], categories=order, ordered=True)
    counts = counts.sort_values("status")
    colours = [RAG_COLOURS.get(s, {}).get("hex", "#ccc") for s in counts["status"]]
    fig = go.Figure(go.Pie(
        labels=counts["status"],
        values=counts["count"],
        hole=0.55,
        marker_colors=colours,
        textinfo="label+value",
        hovertemplate="%{label}: %{value} projects<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="Portfolio RAG Status", font=dict(size=15)),
        showlegend=False,
        margin=dict(t=45, b=10, l=10, r=10),
        height=280,
    )
    return fig


def completion_bar(df: pd.DataFrame) -> go.Figure:
    df = df[["name", "pct_complete", "rag_status"]].copy().sort_values("pct_complete")
    colours = [RAG_COLOURS.get(s, {}).get("hex", "#ccc") for s in df["rag_status"]]
    fig = go.Figure(go.Bar(
        x=df["pct_complete"],
        y=df["name"],
        orientation="h",
        marker_color=colours,
        text=df["pct_complete"].apply(lambda v: f"{v:.0f}%"),
        textposition="outside",
        hovertemplate="%{y}: %{x:.0f}%<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="% Complete by Project", font=dict(size=15)),
        xaxis=dict(range=[0, 115], title="% Complete", ticksuffix="%"),
        yaxis=dict(title=""),
        margin=dict(t=45, b=30, l=10, r=30),
        height=280,
    )
    return fig


def project_gantt(df: pd.DataFrame) -> go.Figure:
    df = df[df["start_date"].notna() & df["end_date"].notna()].copy()
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    df["end_date"] = pd.to_datetime(df["end_date"], errors="coerce")
    df = df.dropna(subset=["start_date", "end_date"])
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Project Timeline", height=200)
        return fig
    colour_map = {s: RAG_COLOURS[s]["hex"] for s in RAG_COLOURS}
    fig = px.timeline(
        df,
        x_start="start_date",
        x_end="end_date",
        y="name",
        color="rag_status",
        color_discrete_map=colour_map,
        hover_data=["phase", "pct_complete", "owner"],
        labels={"name": "Project", "rag_status": "Status"},
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(
        title=dict(text="Project Timeline", font=dict(size=15)),
        height=max(300, len(df) * 45 + 80),
        margin=dict(t=45, b=30, l=10, r=10),
        legend_title="RAG Status",
    )
    return fig


def budget_bar(df: pd.DataFrame) -> go.Figure:
    df = df[df["budget_hkd"] > 0].copy()
    df["name_short"] = df["name"].str[:25]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Budget (HK$)",
        x=df["name_short"],
        y=df["budget_hkd"],
        marker_color="#4472C4",
        hovertemplate="Budget: HK$%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        name="Spend to Date (HK$)",
        x=df["name_short"],
        y=df["spend_to_date"],
        marker_color="#ED7D31",
        hovertemplate="Spend: HK$%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        barmode="group",
        title=dict(text="Budget vs Spend (HK$)", font=dict(size=15)),
        yaxis=dict(tickprefix="HK$", tickformat=",.0f"),
        margin=dict(t=45, b=60, l=10, r=10),
        height=300,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    return fig


def milestone_timeline(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Milestones", height=200)
        return fig
    status_colours = {
        "Complete": "#00B050",
        "Pending":  "#4472C4",
        "At Risk":  "#FFC000",
        "Overdue":  "#FF0000",
    }
    fig = go.Figure()
    for status, grp in df.groupby("status"):
        fig.add_trace(go.Scatter(
            x=pd.to_datetime(grp["due_date"], errors="coerce"),
            y=grp["project_name"],
            mode="markers+text",
            name=status,
            text=grp["name"],
            textposition="top center",
            marker=dict(
                size=12,
                color=status_colours.get(status, "#999"),
                symbol="diamond",
            ),
            hovertemplate="<b>%{text}</b><br>Due: %{x|%d %b %Y}<br>Project: %{y}<extra></extra>",
        ))
    fig.update_layout(
        title=dict(text="Milestone Timeline", font=dict(size=15)),
        xaxis_title="Date",
        yaxis_title="",
        height=max(300, df["project_name"].nunique() * 50 + 100),
        margin=dict(t=45, b=30, l=10, r=10),
    )
    return fig
