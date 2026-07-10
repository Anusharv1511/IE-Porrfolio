"""Page 1 — Labor & Shift Scaling (live version of Project 1)."""

import copy

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

import shared
from project1_labor_shift_scaling.labor_model import (
    bottleneck,
    find_crossover,
    overtime_scenario,
    scenario_row,
    station_requirements,
    takt_time,
    third_shift_scenario,
)

st.set_page_config(page_title="Labor & Shift Scaling", page_icon="🏭",
                   layout="wide")
st.title("Labor & Shift Scaling")
st.caption(
    "Project 1, live. Every control below feeds the same model code that "
    "produced the written case study — results recompute on every change."
)


@st.cache_data
def base_config() -> dict:
    with open(shared.P1_DIR / "config.yaml") as f:
        return yaml.safe_load(f)


cfg = copy.deepcopy(base_config())

# ------------------------------------------------------------- controls
with st.sidebar:
    st.header("Inputs")
    cfg["target_daily_output"] = st.slider(
        "Target output (units/day)", 30, 400,
        int(cfg["target_daily_output"]), 5)
    cfg["labor_rate_per_hr"] = st.number_input(
        "Loaded labor rate ($/hr)", 15.0, 60.0,
        float(cfg["labor_rate_per_hr"]), 0.25)
    cfg["shift_length_hrs"] = st.slider(
        "Shift length (paid hrs)", 6.0, 12.0,
        float(cfg["shift_length_hrs"]), 0.5)
    cfg["paid_break_min_per_shift"] = st.slider(
        "Paid breaks (min/shift)", 0, 60,
        int(cfg["paid_break_min_per_shift"]), 5)
    detail_shifts = st.radio(
        "Shift structure to detail", [1, 2, 3], index=1, horizontal=True)
    cfg["parallel_cells"] = st.number_input(
        "Installed parallel cells", 1, 20, int(cfg["parallel_cells"]))
    with st.expander("Overtime & staffing assumptions"):
        cfg["overtime_multiplier"] = st.slider(
            "OT pay multiplier", 1.0, 2.0,
            float(cfg["overtime_multiplier"]), 0.05)
        cfg["max_overtime_hrs_per_shift"] = st.slider(
            "Max OT (hrs/day)", 0.0, 6.0,
            float(cfg["max_overtime_hrs_per_shift"]), 0.5)
        cfg["staffing_policy"] = st.selectbox(
            "Staffing policy", ["one_per_machine", "shared"],
            help="one_per_machine: an operator tends each required machine. "
                 "shared: operators cover several low-utilization stations.")

with st.expander("Edit station cycle times (seconds per unit)"):
    edited = st.data_editor(
        pd.DataFrame(cfg["stations"]),
        num_rows="dynamic", width="stretch", key="p1_stations")
    stations = [
        {"name": str(r["name"]), "cycle_time_sec": float(r["cycle_time_sec"])}
        for _, r in edited.iterrows()
        if pd.notna(r["name"]) and pd.notna(r["cycle_time_sec"])
        and r["cycle_time_sec"] > 0
    ]
    if stations:
        cfg["stations"] = stations
    else:
        st.warning("At least one valid station is required — using defaults.")

demand = cfg["target_daily_output"]
b_name, b_ct = bottleneck(cfg)
detail = scenario_row(cfg, detail_shifts, demand)
req = station_requirements(cfg, detail_shifts, demand)

# ---------------------------------------------------------- KPI strip
k = st.columns(5)
k[0].metric("Bottleneck", b_name, f"{b_ct:,.0f} s/unit", delta_color="off")
k[1].metric(f"Takt @ {detail_shifts} shift(s)",
            f"{takt_time(cfg, detail_shifts, demand):,.0f} s/unit")
k[2].metric("Headcount / shift", detail["headcount_per_shift"],
            f"{detail['total_headcount']} total", delta_color="off")
k[3].metric("Labor cost / unit",
            f"${detail['labor_cost_per_unit_usd']:,.2f}",
            f"${detail['daily_labor_cost_usd']:,.0f} / day",
            delta_color="off")
k[4].metric("Installed capacity",
            f"{detail['installed_capacity_units_per_day']:,.0f} /day",
            "feasible" if detail["feasible_with_installed_cells"]
            else "OVER capacity",
            delta_color="normal" if detail["feasible_with_installed_cells"]
            else "inverse")
if not detail["feasible_with_installed_cells"]:
    st.error(
        f"Demand of {demand} units/day exceeds the installed capacity of the "
        f"{cfg['parallel_cells']} existing cells under a "
        f"{detail_shifts}-shift structure. Headcount and cost below assume "
        "capacity is added (more machine instances at the bottleneck)."
    )

left, right = st.columns([1.1, 1])

# ------------------------------------- shift structure comparison chart
comp = pd.DataFrame(
    [scenario_row(cfg, s, demand) for s in (1, 2, 3)])
with left:
    st.subheader("Cost per unit by shift structure")
    colors = [
        shared.STEEL if f else shared.GRAY
        for f in comp["feasible_with_installed_cells"]]
    colors[detail_shifts - 1] = shared.AMBER
    fig = go.Figure(go.Bar(
        x=[f"{s} shift{'s' if s > 1 else ''}" for s in comp["shifts"]],
        y=comp["labor_cost_per_unit_usd"],
        marker_color=colors,
        text=[f"${v:,.2f}" + ("" if f else "  (infeasible*)")
              for v, f in zip(comp["labor_cost_per_unit_usd"],
                              comp["feasible_with_installed_cells"])],
        textposition="outside",
    ))
    fig.update_yaxes(title="labor $ / unit", rangemode="tozero")
    st.plotly_chart(shared.style_fig(fig, 380), width="stretch")
    if not comp["feasible_with_installed_cells"].all():
        st.caption("*infeasible: demand exceeds installed-cell capacity "
                   "under that structure; cost shown assumes capacity is added.")

# --------------------------------------- station requirements table
with right:
    st.subheader(f"Station requirements @ {detail_shifts} shift(s)")
    st.dataframe(
        req, width="stretch", hide_index=True,
        column_config={
            "cycle_time_sec": st.column_config.NumberColumn(
                "cycle time (s)", format="%.0f"),
            "machines_required": st.column_config.NumberColumn("machines"),
            "utilization": st.column_config.ProgressColumn(
                "utilization", min_value=0.0, max_value=1.0,
                format="percent"),
        })

# ------------------------------------------- OT vs 3rd shift sensitivity
st.subheader("Overtime vs. adding a 3rd shift")
st.markdown(
    "The 2-shift crew is sized for **base demand**; extra demand is met "
    "either by the whole second-shift crew staying late (paid at the OT "
    "multiplier) or by standing up a full 3rd shift."
)
mults = [round(1.0 + 0.05 * i, 2) for i in range(11)]        # 1.00 … 1.50
rows = []
for m in mults:
    d = demand * m
    ot = overtime_scenario(cfg, d, demand)
    ts = third_shift_scenario(cfg, d)
    rows.append({"demand": d, "mult": m,
                 "ot_cost": ot["daily_labor_cost_usd"],
                 "ot_hours": ot["ot_hours_per_day"],
                 "ot_feasible": ot["ot_feasible_under_cap"],
                 "s3_cost": ts["daily_labor_cost_usd"]})
sens = pd.DataFrame(rows)
xover = find_crossover(cfg, demand)

fig2 = go.Figure()
feas = sens[sens["ot_feasible"]]
infeas = sens[~sens["ot_feasible"]]
fig2.add_scatter(x=feas["demand"], y=feas["ot_cost"], mode="lines+markers",
                 name="2 shifts + OT", line=dict(color=shared.AMBER))
if len(infeas):
    fig2.add_scatter(x=infeas["demand"], y=infeas["ot_cost"],
                     mode="markers", name="OT over daily cap (infeasible)",
                     marker=dict(color=shared.RED, symbol="x", size=10))
fig2.add_scatter(x=sens["demand"], y=sens["s3_cost"], mode="lines+markers",
                 name="3 straight shifts", line=dict(color=shared.STEEL))
if xover:
    fig2.add_vline(x=xover, line_dash="dash", line_color=shared.GRAY,
                   annotation_text=f"crossover ≈ {xover:.0f}/day "
                                   f"({xover / demand - 1:+.0%})",
                   annotation_font_color=shared.TEXT)
fig2.update_xaxes(title="demand (units/day)")
fig2.update_yaxes(title="daily labor cost ($)")
st.plotly_chart(shared.style_fig(fig2, 430), width="stretch")

if xover:
    st.success(
        f"With the current inputs, a 3rd shift becomes the cheaper (or only "
        f"feasible) option at **≈ {xover:.0f} units/day** "
        f"({xover / demand - 1:+.0%} vs base demand)."
    )
else:
    st.info("No crossover found within +100% of base demand — overtime stays "
            "cheaper across the tested range.")

st.caption(
    "Model code: `project1_labor_shift_scaling/labor_model.py` — this page "
    "imports it unchanged. Full assumptions in PROJECT_1_CASE_STUDY.md."
)
