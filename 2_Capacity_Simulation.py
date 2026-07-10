"""Page 2 — Capacity Simulation (live version of Project 2, SimPy)."""

import copy

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

import shared
from project2_des_buffer_sizing.simulation import run_scenarios

st.set_page_config(page_title="Capacity Simulation", page_icon="🏭",
                   layout="wide")
st.title("Capacity Simulation — Discrete Event Simulation")
st.caption(
    "Project 2, live. The exact SimPy model from the buffer-sizing study "
    "runs in this page: edit the line, pick buffer scenarios, and simulate."
)


@st.cache_data
def base_config() -> dict:
    with open(shared.P2_DIR / "config.yaml") as f:
        return yaml.safe_load(f)


cfg = copy.deepcopy(base_config())

# ------------------------------------------------------------- controls
with st.sidebar:
    st.header("Simulation settings")
    cfg["noise_fraction"] = st.slider(
        "Cycle-time noise (± fraction, triangular)", 0.0, 0.5,
        float(cfg["noise_fraction"]), 0.05)
    cfg["replications"] = st.slider(
        "Replications per scenario", 1, 20, 5,
        help="Independent random seeds. More replications = tighter "
             "confidence, longer runtime.")
    cfg["sim_days"] = st.slider("Simulated days per replication", 5, 30, 10)
    cfg["warmup_days"] = st.slider(
        "Warm-up days (excluded from stats)", 0,
        max(0, cfg["sim_days"] - 1), min(2, cfg["sim_days"] - 1))
    cfg["net_production_sec_per_day"] = st.number_input(
        "Net production seconds per day", 10_000, 200_000,
        int(cfg["net_production_sec_per_day"]), 1_000)
    cfg["base_seed"] = st.number_input("Base random seed", 0, 10_000,
                                       int(cfg["base_seed"]))

st.subheader("Line definition")
c1, c2 = st.columns([1.2, 1])
with c1:
    st.markdown("**Stations, in flow order** (add or remove rows to change "
                "the station count):")
    edited = st.data_editor(
        pd.DataFrame(cfg["stations"]),
        num_rows="dynamic", width="stretch", key="p2_stations")
    stations = [
        {"name": str(r["name"]), "cycle_time_sec": float(r["cycle_time_sec"])}
        for _, r in edited.iterrows()
        if pd.notna(r["name"]) and pd.notna(r["cycle_time_sec"])
        and r["cycle_time_sec"] > 0
    ]
with c2:
    st.markdown("**Buffer capacities to test** (WIP allowed in front of each "
                "station):")
    cfg["buffer_scenarios"] = st.multiselect(
        "Buffer scenarios", [1, 2, 3, 5, 8, 10, 15, 20],
        default=[1, 2, 3, 5, 10], label_visibility="collapsed")
    if stations:
        bneck = max(stations, key=lambda s: s["cycle_time_sec"])
        theo = cfg["net_production_sec_per_day"] / bneck["cycle_time_sec"]
        st.metric("Theoretical bottleneck cap",
                  f"{theo:,.1f} units/day",
                  f"{bneck['name']} @ {bneck['cycle_time_sec']:,.0f} s",
                  delta_color="off")

run = st.button("▶ Run simulation", type="primary",
                disabled=not (stations and cfg["buffer_scenarios"]))
if not stations:
    st.warning("Define at least one valid station.")
if not cfg["buffer_scenarios"]:
    st.warning("Pick at least one buffer scenario.")

if run:
    cfg["stations"] = stations
    cfg["buffer_scenarios"] = sorted(cfg["buffer_scenarios"])
    n_runs = len(cfg["buffer_scenarios"]) * cfg["replications"]
    with st.spinner(f"Running {n_runs} replications "
                    f"({len(cfg['buffer_scenarios'])} scenarios × "
                    f"{cfg['replications']} seeds)…"):
        results, util = run_scenarios(cfg)
    st.session_state["p2_results"] = (results, util, copy.deepcopy(cfg))

if "p2_results" in st.session_state:
    results, util, used = st.session_state["p2_results"]
    bneck = max(used["stations"], key=lambda s: s["cycle_time_sec"])
    theo = used["net_production_sec_per_day"] / bneck["cycle_time_sec"]

    st.divider()
    best = results.loc[results["throughput_units_per_day"].idxmax()]
    m = st.columns(4)
    m[0].metric("Best mean throughput",
                f"{best['throughput_units_per_day']:,.2f} /day",
                f"@ buffer {int(best['buffer_capacity'])}",
                delta_color="off")
    m[1].metric("Theoretical cap", f"{theo:,.1f} /day",
                bneck["name"], delta_color="off")
    m[2].metric("Throughput gain, smallest→largest buffer",
                f"{results.iloc[-1]['throughput_units_per_day'] - results.iloc[0]['throughput_units_per_day']:+,.2f} /day")
    m[3].metric("WIP growth, smallest→largest buffer",
                f"{results.iloc[-1]['avg_wip_units'] - results.iloc[0]['avg_wip_units']:+,.1f} units",
                delta_color="off")

    g1, g2 = st.columns(2)
    with g1:
        fig = go.Figure()
        fig.add_scatter(
            x=results["buffer_capacity"],
            y=results["throughput_units_per_day"],
            error_y=dict(type="data", array=results["throughput_sd"]),
            mode="lines+markers", name="simulated throughput",
            line=dict(color=shared.AMBER))
        fig.add_hline(y=theo, line_dash="dash", line_color=shared.GRAY,
                      annotation_text=f"bottleneck cap ({theo:,.1f}/day)",
                      annotation_font_color=shared.TEXT)
        fig.update_xaxes(title="buffer capacity (units)")
        fig.update_yaxes(title="throughput (units/day)")
        fig.update_layout(title="Throughput vs. buffer size "
                                "(mean ± sd over replications)")
        st.plotly_chart(shared.style_fig(fig, 400), width="stretch")

    with g2:
        fig = go.Figure(go.Scatter(
            x=results["buffer_capacity"], y=results["avg_wip_units"],
            mode="lines+markers", line=dict(color=shared.STEEL)))
        fig.update_xaxes(title="buffer capacity (units)")
        fig.update_yaxes(title="average WIP on the line (units)")
        fig.update_layout(title="WIP vs. buffer size")
        st.plotly_chart(shared.style_fig(fig, 400), width="stretch")

    fig = go.Figure()
    order = [s["name"] for s in used["stations"]]
    for i, cap in enumerate(sorted(util["buffer_capacity"].unique())):
        sub = util[util["buffer_capacity"] == cap].set_index("station")
        sub = sub.reindex(order)
        fig.add_bar(x=order, y=sub["utilization"], name=f"buffer {cap}",
                    marker_color=shared.SERIES[i % len(shared.SERIES)])
    fig.update_layout(barmode="group",
                      title="Station utilization by buffer scenario")
    fig.update_yaxes(title="utilization", tickformat=".0%",
                     range=[0, 1.05])
    st.plotly_chart(shared.style_fig(fig, 420), width="stretch")

    if results["throughput_units_per_day"].max() >= theo * 0.98:
        st.info(
            "**Reading the result:** throughput is pinned at the bottleneck's "
            "theoretical cap — extra buffer converts directly into WIP, not "
            "output. On a line this unbalanced, capital belongs at the "
            "bottleneck, not in racks. (Try a balanced line — set all cycle "
            "times within ~±10% of each other and raise the noise — to see "
            "the classic diminishing-returns buffer curve instead.)"
        )

    with st.expander("Result tables & downloads"):
        st.dataframe(results, width="stretch", hide_index=True)
        st.dataframe(util, width="stretch", hide_index=True)
        st.download_button("Download scenario results (CSV)",
                           results.to_csv(index=False),
                           "buffer_scenario_results.csv")
        st.download_button("Download utilization (CSV)",
                           util.to_csv(index=False),
                           "station_utilization.csv")
else:
    st.info("Configure the line above, then press **Run simulation**.")

st.caption(
    "Model code: `project2_des_buffer_sizing/simulation.py` — this page "
    "imports it unchanged. Processing times ~ Triangular(ct·(1−noise), ct, "
    "ct·(1+noise)); push release with infinite raw material. Full "
    "methodology in PROJECT_2_CASE_STUDY.md."
)
