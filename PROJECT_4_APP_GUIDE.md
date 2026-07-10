# Project 4 — Interactive Portfolio App (Streamlit)

A multi-page Streamlit application that unifies Projects 1–3 into a single
live, shareable tool. Each page imports the **existing model code
unchanged** — the app is a front end, not a rewrite:

| Page | What it does | Underlying code |
|---|---|---|
| Home | Explains the portfolio, shows the disclaimer, embeds all three case studies | `project4_streamlit_app/app.py` |
| 1 · Labor & Shift Scaling | Live sliders for demand, labor rate, shift length, breaks, and shift structure; recomputes headcount, cost/unit, station requirements, and the OT-vs-3rd-shift crossover on every change | `project1_labor_shift_scaling/labor_model.py` |
| 2 · Capacity Simulation | Editable station table (add/remove stations, change cycle times), buffer scenarios, noise and replication controls, and a **Run simulation** button that executes the SimPy model live | `project2_des_buffer_sizing/simulation.py` |
| 3 · Cost & OEE Dashboard | Native Plotly rebuild of the OEE trend, cost-per-unit trend, downtime Pareto, and per-cell OEE charts — computed by the same five SQL queries against the same SQLite databases, with a Part A (seed) / Part B (UCI AI4I 2020) toggle | `project3_oee_dashboard/sql/queries.sql` + `oee_seed.db` / `oee_ai4i.db` |

The visual theme (graphite panels, safety-amber accent) lives in
`.streamlit/config.toml` at the repository root; Plotly styling is
centralized in `project4_streamlit_app/shared.py`.

---

## Run it locally

From the **repository root** (`ie-portfolio/`):

```bash
pip install -r requirements.txt
streamlit run project4_streamlit_app/app.py
```

The app opens at `http://localhost:8501`. Python 3.10+ recommended.
Run from the repo root so Streamlit picks up `.streamlit/config.toml`
(theme) and the pages can locate the sibling project folders.

A smoke test covering all four pages (including a live simulation run and
both dataset toggles) is included:

```bash
python project4_streamlit_app/smoke_test.py
```

> Note: `requirements.txt` pins `pyarrow<25` deliberately — pyarrow 25.0.0
> showed an intermittent crash serializing string DataFrames in Streamlit
> script threads during testing. Keep the pin unless you re-verify.

---

## Deploy to Streamlit Community Cloud (free)

1. **Push the whole `ie-portfolio/` folder to a public GitHub repository**
   (the app needs the sibling project folders — models, SQL, `.db` files,
   and CSVs — so push everything, not just `project4_streamlit_app/`).
   The two SQLite databases are small and committed on purpose; if they
   are ever missing, page 3 rebuilds them in memory from the CSVs.
2. Go to **share.streamlit.io** and sign in with GitHub.
3. Click **Create app → Deploy a public app from GitHub** and fill in:
   - **Repository:** `<your-username>/<your-repo>`
   - **Branch:** `main`
   - **Main file path:** `project4_streamlit_app/app.py`
4. Click **Deploy**. First build takes a few minutes (it installs
   `requirements.txt` from the repo root). You get a permanent URL like
   `https://<app-name>.streamlit.app`.
5. Put that URL in the top-level `README.md` (a placeholder is waiting),
   on your resume, and in your LinkedIn projects section.

Free-tier notes: the app sleeps after inactivity and takes ~30–60 s to wake
— open it a few minutes **before** an interview. Everything here fits
comfortably within free-tier resource limits (the default simulation
settings finish in a few seconds).

---

## Interview demo walkthrough (~5 minutes)

A suggested click-path with talking points. Practice it once; the goal is
to show *engineering judgment*, not just charts.

**0. Home page (20 s).**
Say: "These are three independent portfolio projects seeded from a
facility study I conducted myself — a five-cell flange machining line with
a 2,060-second bottleneck — and this app runs all three models live.
Nothing here is employer work product." Point at the disclaimer; scroll
past the case-study expanders to show the written methodology exists.

**1. Labor & Shift Scaling (90 s).**
- Open the page. Point at the KPI strip: "At the verified 150 units/day on
  two shifts, the model sizes the bottleneck fleet at five machines
  running 99% utilization — 20 heads total, about $28 of labor per unit."
- Drag **Target output** from 150 to 200. Say: "Everything recomputes —
  watch the cost-per-unit bar and the crossover line move."
- Point at the OT-vs-3rd-shift chart: "The interesting output isn't a
  number, it's a decision rule: below the crossover you flex with
  overtime, above it a third shift is cheaper — and past a point OT is
  simply infeasible under the daily cap."
- If asked about assumptions: open the sidebar expander (OT multiplier,
  staffing policy) — "every assumption is a visible, adjustable input."

**2. Capacity Simulation (90 s).**
- Say: "Static math says the bottleneck caps this cell at about 30 units a
  day. The question buffers are supposed to answer is whether variability
  steals throughput. So I simulated it."
- Click **Run simulation** with defaults. While it runs: "SimPy discrete
  event simulation, triangular noise on every cycle, multiple independent
  replications."
- Point at the flat throughput line pinned to the cap: "Honest result:
  on a line this unbalanced, buffers buy zero throughput — they only buy
  WIP. The capital belongs at the bottleneck. I'd rather show a true
  negative result than a pretty fake curve."
- Optional flourish: in the station table, cut Facing/Turning to ~500 s,
  raise noise to 0.3, re-run — "on a *balanced* line, buffers matter; you
  get the classic diminishing-returns curve. Same model, different
  physics."

**3. Cost & OEE Dashboard (90 s).**
- Say: "All the math on this page is SQL — window functions for rolling
  averages and the Pareto — pandas just carries results to the charts."
  Open the "SQL behind this page" expander for two seconds as proof.
- Part A: point at the Pareto. "Top downtime cause is forklift wait —
  that's the single shared forklift from the real study showing up in the
  data. 90.9% OEE against the 85% world-class reference."
- Flip the toggle to **Part B**. "Same schema, same queries, zero code
  changes, run against the public UCI AI4I 2020 predictive-maintenance
  dataset — 73.5% OEE, heat-dissipation failures dominate, and Line H is
  the drag. That's the generalization test: the pipeline isn't hard-coded
  to my data."
- Close: "And the CSVs behind every chart export directly for Tableau or
  Power BI" — open the downloads expander briefly.

**Anticipated questions & one-line answers**
- *"Where does the data come from?"* — Seed numbers from a study I
  personally conducted; Part A is synthetic with a fully documented
  generation method; Part B is a public UCI dataset. The two are never
  blended.
- *"Why is 2 shifts the answer at base demand?"* — One shift can't
  physically make 150/day with five installed cells; three shifts spread
  the same fixed crews over more paid hours per unit.
- *"What would you do next?"* — Add stochastic downtime to the DES,
  pull the OEE tables from a live historian instead of CSVs, and wire the
  labor model's output into a weekly staffing recommendation.
