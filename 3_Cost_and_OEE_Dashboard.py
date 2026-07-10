"""Page 3 — Cost & OEE Dashboard (native Plotly rebuild of Project 3).

All analytics run as SQL (SQLite window functions) via the exact
queries in project3_oee_dashboard/sql/queries.sql. The page reads the
prebuilt .db files; if one is missing it rebuilds it in memory from the
schema-conformant CSVs, so the app is fully self-contained.
"""

import re
import sqlite3

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

import shared

st.set_page_config(page_title="Cost & OEE Dashboard", page_icon="🏭",
                   layout="wide")
st.title("Cost & OEE Dashboard")
st.caption(
    "Project 3, rebuilt natively. Every number on this page is computed by "
    "SQL — the same five named queries the batch pipeline exports for "
    "Tableau / Power BI — rendered here with Plotly."
)

DATASETS = {
    "Part A — Seed case (synthetic flange line)": {
        "db": shared.P3_DIR / "oee_seed.db",
        "csv_dir": shared.P3_DIR / "data",
        "note": (
            "90 generated weekdays across 5 cells, seeded from the real "
            "study: 2,060 s bottleneck cycle time, 1,040 planned min/day, "
            "and a downtime catalog led by *forklift wait* — the facility's "
            "documented single shared forklift. Synthetic by construction; "
            "generation methodology in the case study."),
    },
    "Part B — UCI AI4I 2020 (public dataset)": {
        "db": shared.P3_DIR / "oee_ai4i.db",
        "csv_dir": shared.P3_DIR / "part_b" / "data",
        "note": (
            "The public UCI *AI4I 2020 Predictive Maintenance* dataset "
            "(10,000 machine cycles, labeled failure modes) mapped onto the "
            "same schema — machine types L/M/H become lines, failures become "
            "scrap + downtime events with assumed MTTRs. The identical SQL "
            "runs unchanged, demonstrating the pipeline generalizes. Kept "
            "strictly separate from the seed data."),
    },
}


@st.cache_data
def named_queries() -> dict:
    text = (shared.P3_DIR / "sql" / "queries.sql").read_text()
    parts = re.split(r"--\s*name:\s*(\w+)", text)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}


@st.cache_data
def run_queries(label: str) -> dict:
    ds = DATASETS[label]
    if ds["db"].exists():
        con = sqlite3.connect(f"file:{ds['db']}?mode=ro", uri=True)
    else:  # self-contained fallback: rebuild in memory from the CSVs
        con = sqlite3.connect(":memory:")
        con.executescript((shared.P3_DIR / "sql" / "schema.sql").read_text())
        for table in ["production", "downtime", "labor"]:
            pd.read_csv(ds["csv_dir"] / f"{table}.csv").to_sql(
                table, con, if_exists="append", index=False)
    try:
        return {name: pd.read_sql_query(sql, con)
                for name, sql in named_queries().items()}
    finally:
        con.close()


choice = st.radio("Dataset", list(DATASETS.keys()), horizontal=True,
                  label_visibility="collapsed")
st.caption(DATASETS[choice]["note"])
res = run_queries(choice)
oee_d = res["oee_daily"]
cpu = res["cost_per_unit_daily"]
pareto = res["downtime_pareto"]
by_cell = res["oee_by_cell"]

# ---------------------------------------------------------- KPI strip
k = st.columns(6)
k[0].metric("Mean OEE", f"{oee_d['oee'].mean():.1%}")
k[1].metric("Availability", f"{oee_d['availability'].mean():.1%}")
k[2].metric("Performance", f"{oee_d['performance'].mean():.1%}")
k[3].metric("Quality", f"{oee_d['quality'].mean():.1%}")
k[4].metric("Mean cost / good unit", f"${cpu['cost_per_unit'].mean():,.2f}",
            f"${cpu['cost_per_unit'].min():,.2f}–"
            f"${cpu['cost_per_unit'].max():,.2f}", delta_color="off")
k[5].metric("Top downtime cause", pareto.iloc[0]["cause"],
            f"{pareto.iloc[0]['pct_of_total']:.1f}% of minutes",
            delta_color="off")

g1, g2 = st.columns(2)

# ------------------------------------------------------------ OEE trend
with g1:
    x = pd.to_datetime(oee_d["prod_date"])
    fig = go.Figure()
    fig.add_scatter(x=x, y=oee_d["oee"] * 100, mode="lines", name="daily OEE",
                    line=dict(color=shared.GRAY, width=1), opacity=0.6)
    fig.add_scatter(x=x, y=oee_d["oee_7day_avg"] * 100, mode="lines",
                    name="7-day rolling avg",
                    line=dict(color=shared.AMBER, width=2.5))
    fig.add_hline(y=85, line_dash="dash", line_color=shared.GREEN,
                  annotation_text="85% world-class ref",
                  annotation_font_color=shared.TEXT)
    fig.update_yaxes(title="OEE (%)")
    fig.update_layout(title="OEE trend (SQL: oee_daily — window function "
                            "rolling average)")
    st.plotly_chart(shared.style_fig(fig, 400), width="stretch")

# --------------------------------------------------------- cost trend
with g2:
    xc = pd.to_datetime(cpu["prod_date"])
    fig = go.Figure()
    fig.add_scatter(x=xc, y=cpu["cost_per_unit"], mode="lines", name="daily",
                    line=dict(color=shared.GRAY, width=1), opacity=0.6)
    fig.add_scatter(x=xc, y=cpu["cpu_7day_avg"], mode="lines",
                    name="7-day rolling avg",
                    line=dict(color=shared.STEEL, width=2.5))
    fig.update_yaxes(title="labor $ / good unit", tickprefix="$")
    fig.update_layout(title="Labor cost per good unit "
                            "(SQL: cost_per_unit_daily)")
    st.plotly_chart(shared.style_fig(fig, 400), width="stretch")

g3, g4 = st.columns(2)

# -------------------------------------------------------------- Pareto
with g3:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=pareto["cause"], y=pareto["minutes"],
                name="downtime minutes", marker_color=shared.RED)
    fig.add_scatter(x=pareto["cause"], y=pareto["cumulative_pct"],
                    mode="lines+markers", name="cumulative %",
                    line=dict(color=shared.TEXT), secondary_y=True)
    fig.add_hline(y=80, line_dash="dot", line_color=shared.GRAY,
                  secondary_y=True)
    fig.update_yaxes(title_text="minutes", secondary_y=False)
    fig.update_yaxes(title_text="cumulative %", range=[0, 105],
                     secondary_y=True, showgrid=False)
    fig.update_layout(title="Downtime Pareto (SQL: downtime_pareto — "
                            "cumulative window function)")
    st.plotly_chart(shared.style_fig(fig, 420), width="stretch")

# ------------------------------------------------- per-cell components
with g4:
    fig = go.Figure()
    for col, color in [("availability", shared.STEEL),
                       ("performance", shared.GREEN),
                       ("quality", "#CCB974"),
                       ("oee", shared.RED)]:
        fig.add_bar(x=by_cell["cell_id"], y=by_cell[col] * 100, name=col,
                    marker_color=color)
    fig.update_layout(barmode="group",
                      title="OEE components by cell / line "
                            "(SQL: oee_by_cell)")
    fig.update_yaxes(title="%", range=[0, 105])
    st.plotly_chart(shared.style_fig(fig, 420), width="stretch")

with st.expander("Query results & downloads (Tableau / Power BI ready)"):
    tabs = st.tabs(list(res.keys()))
    for tab, (name, df) in zip(tabs, res.items()):
        with tab:
            st.dataframe(df, width="stretch", hide_index=True)
            st.download_button(f"Download {name}.csv",
                               df.to_csv(index=False), f"{name}.csv",
                               key=f"dl_{choice}_{name}")

with st.expander("The SQL behind this page"):
    st.markdown(
        "All OEE, rolling-average, and Pareto math happens in SQLite — "
        "pandas only ferries results to Plotly:")
    st.code((shared.P3_DIR / "sql" / "queries.sql").read_text(),
            language="sql")

st.caption(
    "Pipeline code: `project3_oee_dashboard/` (generation, schema, queries, "
    "batch exports). The two datasets are kept strictly separate — separate "
    "databases, separate CSVs — and are never blended. Full methodology and "
    "Part B mapping assumptions in PROJECT_3_CASE_STUDY.md."
)
