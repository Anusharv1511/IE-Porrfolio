"""Landing page for the IE portfolio app."""

import re

import streamlit as st

import shared

st.set_page_config(
    page_title="IE Portfolio — Interactive Models",
    page_icon="🏭",
    layout="wide",
)

st.title("Industrial Engineering Portfolio — Interactive Models")
st.caption(
    "Labor & shift scaling · discrete event simulation · SQL-backed OEE "
    "and cost analytics — one app, three live models."
)

st.info(shared.DISCLAIMER, icon="ℹ️")

st.markdown(
    """
This app unifies three standalone industrial-engineering projects into one
interactive tool. All three are seeded from the same real study of a
five-cell flange machining facility (five stations per cell, a 2,060-second
Facing/Turning bottleneck, a verified 150 units/day), and every model runs
**live in this app** — change an input and the analysis recomputes.
"""
)

pages = [
    (
        "pages/1_Labor_and_Shift_Scaling.py",
        "1 · Labor & Shift Scaling",
        "Headcount, shift-structure economics, and the overtime-vs-third-shift "
        "crossover — recomputed in real time as you move the sliders.",
    ),
    (
        "pages/2_Capacity_Simulation.py",
        "2 · Capacity Simulation (SimPy)",
        "A discrete event simulation of the serial line. Edit stations, cycle "
        "times, and buffers, then run replications live and see throughput, "
        "WIP, and utilization.",
    ),
    (
        "pages/3_Cost_and_OEE_Dashboard.py",
        "3 · Cost & OEE Dashboard (SQL)",
        "OEE, cost-per-unit, and downtime Pareto charts computed by SQL "
        "queries against a SQLite database — with a toggle between the "
        "synthetic seed dataset and the public UCI AI4I 2020 dataset.",
    ),
]
cols = st.columns(3)
for col, (path, label, blurb) in zip(cols, pages):
    with col:
        with st.container(border=True):
            st.page_link(path, label=f"**{label}**", icon="➡️")
            st.markdown(blurb)

st.divider()

st.subheader("Case studies")
st.markdown(
    "Each underlying project ships with a full written case study — "
    "methodology, assumptions, verified results, and honest limitations. "
    "They are included below verbatim from the repository."
)

CASE_STUDIES = [
    ("Project 1 — Labor & Shift Scaling Model",
     shared.P1_DIR / "PROJECT_1_CASE_STUDY.md"),
    ("Project 2 — DES Capacity & Buffer Sizing",
     shared.P2_DIR / "PROJECT_2_CASE_STUDY.md"),
    ("Project 3 — Cost-per-Unit & OEE Dashboard",
     shared.P3_DIR / "PROJECT_3_CASE_STUDY.md"),
]
for title, path in CASE_STUDIES:
    with st.expander(title):
        if path.exists():
            text = path.read_text()
            # Static chart references live in the repo, not the app bundle.
            text = re.sub(
                r"!\[[^\]]*\]\([^)]+\)",
                "*(static chart — see the `outputs/` folder in the repository)*",
                text,
            )
            st.markdown(text)
            st.download_button(
                "Download this case study (.md)",
                data=path.read_text(),
                file_name=path.name,
                key=f"dl_{path.name}",
            )
        else:
            st.warning(f"Case study not found at `{path}`.")

st.divider()
st.caption(
    "Stack: Python · Streamlit · Plotly · SimPy · SQLite (window-function "
    "SQL) · pandas. Source, configs, and reproducible pipelines live in the "
    "repository this app deploys from."
)
