import json
import math
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import services as svc  # noqa: E402
from services import DashboardDataError, ROUTE_IDS  # noqa: E402

DARK, GREEN, GREY = "#0f3d2e", "#2e7d4f", "#b8c4bc"
NAV = {"Dashboard": "🏠", "Simulation": "🧪", "Optimization": "📈",
       "Knowledge Base": "📘", "Results": "📊", "Reports": "📄"}

st.set_page_config(page_title="Event Traffic Management IDSS", layout="wide")
st.markdown(f"""
<style>
.stApp {{ background: #f4f6f4; }}
[data-testid="stSidebar"] {{ background: {DARK}; }}
[data-testid="stSidebar"] * {{ color: white !important; }}
[data-testid="stSidebar"] [data-baseweb="select"] * {{
    color: #222 !important;
}}
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] * {{
    color: #222 !important;
}}
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {{ display: none; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{ padding: 8px 10px; border-radius: 8px; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background: rgba(255,255,255,0.15); }}
.card-title {{ background: {DARK}; color: white; padding: 8px 14px; border-radius: 8px 8px 0 0;
  font-weight: 600; margin-top: 10px; }}
.step {{ background: white; border: 1px solid #d5ddd7; border-radius: 8px; padding: 8px 10px;
  text-align: center; font-size: 13px; }}
.main-title {{ font-size: 38px !important; font-weight: 800 !important; color: {DARK}; margin-bottom: 0; }}
.sub-title {{ color: #444; margin-top: 0; }}
[data-testid="stElementToolbar"] {{ display: none; }}
</style>""", unsafe_allow_html=True)


def card(title):
    st.markdown(f'<div class="card-title">{title}</div>', unsafe_allow_html=True)
    return st.container(border=True)


def fmt(v, unit="", nd=2):
    return "-" if v is None else f"{v:,.{nd}f}{(' ' + unit) if unit else ''}"


@st.cache_data(show_spinner=False)
def cached_saved(scenario: str, version: float):
    return svc.load_saved_run(scenario)


@st.cache_data(show_spinner=False)
def cached_summary(version: float):
    return svc.all_saved_summary()


# ----------------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------------
ss = st.session_state
ss.setdefault("live_run", None)        # finished live optimization run
ss.setdefault("live_baseline", None)   # baseline-only run (Simulation page)
ss.setdefault("selected", {})          # run key -> selected alternative id
ss.setdefault("running", False)

# ----------------------------------------------------------------------------
# Sidebar: navigation + scenario selection (BEFORE loading data)
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🚗 IDSS")
    page = st.radio("Navigation", list(NAV), format_func=lambda p: f"{NAV[p]}  {p}",
                    label_visibility="collapsed")
    st.markdown("---")
    scenario = st.selectbox("Event scenario (saved results)", list(svc.SCENARIOS), index=1)
    options = ["Saved pilot results"] + (["Latest live run"] if ss.live_run else [])
    source = st.radio("Active results", options)
    st.caption("Saved results are recorded pilot runs, not live simulations.")

# ----------------------------------------------------------------------------
# Load the active run (clear error, never a silent fallback)
# ----------------------------------------------------------------------------
try:
    if source == "Latest live run" and ss.live_run:
        run = ss.live_run
    else:
        run = cached_saved(scenario, svc.file_version(scenario))
except DashboardDataError as error:
    st.error(f"Could not load results: {error}")
    st.stop()
except Exception as error:  # unexpected file format etc.
    st.error(f"Unexpected problem while loading results ({type(error).__name__}): {error}")
    st.stop()

recommended_id = next(a["alternative_id"] for a in run["alternatives"] if a["is_recommended"])
selected_id = ss.selected.get(run["key"], recommended_id)
selected_alt = svc.find_alternative(run, selected_id)
base, opt = run["baseline"], run["optimized"]

st.markdown('<p class="main-title">Event Traffic Management IDSS</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Intelligent Decision Support System for Post-Event Traffic</p>',
            unsafe_allow_html=True)
st.caption(f"**{run['label']}** · scenario: {run['scenario']} ({run['vehicle_count']:,} vehicles) · "
           f"seed {run['seed']} · network {run['network_version']} · {run['data_source']}")


# ----------------------------------------------------------------------------
# Reusable pieces
# ----------------------------------------------------------------------------
def network_figure(allocation):
    """Schematic map using simulation/route_mapping.json: R1 east, counter-clockwise."""
    info = svc.route_colors()
    fig = go.Figure()
    biggest = max(allocation.values())
    fig.add_shape(type="circle", x0=-1.5, y0=-1.5, x1=1.5, y1=1.5,
                  line=dict(color="#555", width=6, dash="solid"))   # ring road
    for i, route in enumerate(ROUTE_IDS):
        a = math.radians(45 * i)
        x0, y0, x1, y1 = 1.5 * math.cos(a), 1.5 * math.sin(a), 3.4 * math.cos(a), 3.4 * math.sin(a)
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", hoverinfo="skip", showlegend=False,
                                 line=dict(color=info[route]["color"], width=3 + 12 * allocation[route] / biggest)))
        fig.add_annotation(x=3.75 * math.cos(a), y=3.75 * math.sin(a), showarrow=False, borderpad=3,
                           text=f"<b>{route}</b> {info[route]['direction']}<br>{allocation[route]} veh",
                           bgcolor=DARK, font=dict(color="white", size=11))
    fig.add_shape(type="circle", x0=-0.8, y0=-0.8, x1=0.8, y1=0.8, fillcolor="#cfd8d2", line=dict(color=DARK))
    fig.add_annotation(x=0, y=0, text="<b>Stadium</b>", showarrow=False)
    for name, ang, label in (("P1", 0, "East"), ("P2", 90, "North"), ("P3", 180, "West"), ("P4", 270, "South")):
        a = math.radians(ang)
        fig.add_annotation(x=1.15 * math.cos(a), y=1.15 * math.sin(a), text=f"<b>{name}</b>", showarrow=False,
                           bgcolor="#ffe9a8", bordercolor="#a08000", borderpad=2, font=dict(size=10))
    fig.update_xaxes(visible=False, range=[-5.4, 5.4])
    fig.update_yaxes(visible=False, range=[-4.6, 4.6], scaleanchor="x")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=420, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)")
    return fig


def metric_rows(b, o, bd, od):
    rows = []
    for key, label, unit, lower_better in svc.METRICS:
        ch = svc.pct_change(b[key], o[key])
        rows.append({"Metric": f"{label} ({unit})", "Before": b[key], "After": o[key],
                     "Change": None if ch is None else round(ch, 2),
                     "Direction": "-" if ch in (None, 0) else
                     ("improved" if (ch < 0) == lower_better else "worse")})
    rows.append({"Metric": "Mean insertion delay (s)", "Before": bd.get("mean_depart_delay_s"),
                 "After": od.get("mean_depart_delay_s"), "Change": None, "Direction": "reported separately"})
    return pd.DataFrame(rows)


def kpi_block(b, o):
    cols = st.columns(5)
    for col, (key, label, unit, lower_better) in zip(cols, svc.METRICS):
        ch = svc.pct_change(b[key], o[key])
        nd = 0 if key in ("clearance_time_s", "completed_vehicles") else 2
        col.metric(f"{label} ({unit})", fmt(o[key], nd=nd),
                   None if ch is None else f"{ch:+.2f}% vs baseline ({fmt(b[key], nd=nd)})",
                   delta_color="inverse" if lower_better else "normal")


def replay_panel(label, cfg_getter):
    st.markdown(f"**SUMO GUI replay: {label}**")
    try:
        cfg = cfg_getter()
    except Exception as error:
        st.error(f"Could not prepare replay: {error}")
        return
    st.code(svc.gui_command(cfg), language="bash")
    st.caption("Run this from the project folder (Scale Traffic stays at 1). "
               "A remote browser cannot open your desktop GUI automatically.")
    if st.button("Open SUMO GUI on this computer", key=f"gui_{label}"):
        ok, msg = svc.launch_gui(cfg)
        (st.success if ok else st.warning)(msg)


def risk_panel(alt):
    risk = svc.risk_for(run, alt)
    if risk.get("error"):
        st.warning(f"Risk analysis not available for this plan: {risk['error']}")
        return
    rows, flagged = [], []
    for c in risk["cases"]:
        over = [f"{r}: {c['allocation_counts'][r]} assigned vs {c['route_capacity'][r]}"
                for r in c["exceeded_routes"]]
        rows.append({"Case": c["scenario"], "Result": "OK" if c["capacity_feasible"] else "FAILS capacity check",
                     "Demand": c["demand_vehicles"], "Details": "; ".join(over) or "-",
                     "Assumption": c["assumption"]})
        if over:
            flagged.append(f"**{c['scenario']}** → " + "; ".join(over))
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    for f in flagged:
        st.warning(f)
    st.caption("Preliminary capacity checks on assumed capacities. These are NOT new SUMO simulations "
               "and not a safety guarantee.")


# ============================================================================
# PAGE: Dashboard
# ============================================================================
if page == "Dashboard":
    left, right = st.columns([1.3, 1])
    with left:
        with card("Stadium Traffic Network (8 exit routes, 4 parking lots)"):
            st.plotly_chart(network_figure(selected_alt["simulation"]["allocation_counts"]), width="stretch")
            st.caption(f"Schematic and illustrative (not to scale). Showing plan {selected_id}"
                       f"{' (algorithm recommendation)' if selected_id == recommended_id else ' (your selection)'}. "
                       "Colors and directions come from simulation/route_mapping.json. "
                       "Use the Simulation/Results pages for the actual SUMO GUI replay.")
    with right:
        with card("Recommended Distribution (IDSS)"):
            alloc = selected_alt["simulation"]["allocation_counts"]
            total = sum(alloc.values())
            dist = pd.DataFrame({"Route": ROUTE_IDS, "Assigned vehicles": [alloc[r] for r in ROUTE_IDS],
                                 "Share": [alloc[r] / total * 100 for r in ROUTE_IDS],
                                 "Capacity": [run["config"].route_capacity[r] for r in ROUTE_IDS]})
            st.dataframe(dist, hide_index=True, width="stretch", column_config={
                "Share": st.column_config.ProgressColumn("Share", format="%.1f%%", min_value=0, max_value=100)})
        with card("System Workflow (IDSS)"):
            steps = ["Input", "Simulate<br>SUMO + TraCI", "Optimize<br>Hill Climbing",
                     "Recommend<br>R1 - R8", "Support<br>Traffic manager"]
            st.markdown('<div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">'
                        + "<span>→</span>".join(f'<div class="step">{s}</div>' for s in steps) + "</div>",
                        unsafe_allow_html=True)
    with card("Before vs. after (baseline vs. recommended plan)"):
        kpi_block(base, opt)
        d = run["delay_reduction_pct"]
        delay_text = f"{d:.2f}%" if d is not None else "N/A"
        st.caption(f"Average delay reduction: {delay_text}. Baseline knowledge decision: "
                   f"**{run['baseline_inference']['decision'].upper()}**.")
    with card("Average delay by gate: baseline vs. optimized"):
        bg, og = run["baseline_details"]["per_gate"], run["optimized_details"]["per_gate"]
        fig = go.Figure([go.Bar(name="Baseline", x=ROUTE_IDS, y=[bg[r]["average_delay_s"] for r in ROUTE_IDS],
                                marker_color=GREY),
                         go.Bar(name="Optimized", x=ROUTE_IDS, y=[og[r]["average_delay_s"] for r in ROUTE_IDS],
                                marker_color=GREEN)])
        fig.update_layout(barmode="group", height=300, margin=dict(l=0, r=0, t=10, b=0),
                          yaxis_title="Average delay (s)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")

# ============================================================================
# PAGE: Simulation
# ============================================================================
elif page == "Simulation":
    ok, why = svc.sumo_available()
    with card("Scenario configuration"):
        with st.form("sim_form"):
            c1, c2, c3 = st.columns(3)
            f_scen = c1.selectbox("Scenario", list(svc.SCENARIOS), index=list(svc.SCENARIOS).index(scenario))
            f_seed = c2.number_input("Random seed", min_value=0, value=42, step=1)
            f_custom = c3.number_input("Custom vehicle count (0 = use scenario)", min_value=0, value=0, step=50)
            st.caption("Departure window (1800 s) and route capacities come from config/scenarios.json. "
                       "Capacities are modeled assumptions; changing them does not change physical signal throughput.")
            go_sim = st.form_submit_button("▶ Run Simulation (baseline only)", disabled=not ok or ss.running)
        if not ok:
            st.warning(f"Live simulation is disabled: {why} Saved results still work on every page.")
        if go_sim:
            ss.running = True
            ss.live_baseline = None
            ss.live_config = None
            try:
                config = svc.build_config(f_scen, int(f_seed), int(f_custom) or None)
                with st.spinner("Running SUMO baseline (about 10-60 seconds)..."):
                    ss.live_baseline = {"config": config, **svc.run_live_baseline(config)}
                ss.live_config = config
                st.success("Baseline finished.")
            except DashboardDataError as error:
                st.error(str(error))
            except Exception as error:
                st.error(f"Simulation failed ({type(error).__name__}): {error}")
            finally:
                ss.running = False

    lb = ss.live_baseline
    if lb:
        with card("Live baseline result"):
            r = lb["result"]
            st.caption(f"Scenario {lb['config'].scenario_id}, {lb['config'].vehicle_count} vehicles, seed {lb['config'].seed}")
            c = st.columns(5)
            c[0].metric("Average delay", fmt(r.average_delay_s, "s"))
            c[1].metric("Travel time", fmt(r.average_travel_time_s, "s"))
            c[2].metric("Clearance", fmt(r.clearance_time_s, "s", 0))
            c[3].metric("Mean queue", fmt(r.mean_queue_vehicles, "veh"))
            c[4].metric("Completed", f"{r.completed_vehicles}/{r.departed_vehicles}")
            inf = lb["inference"]
            (st.error if inf["decision"] == "reject" else st.success)(
                f"Knowledge decision for the baseline: **{inf['decision'].upper()}**. "
                + " ".join(inf["warnings"]))
            for w in r.warnings:
                st.warning(w)
    with card("Saved baseline (selected scenario)"):
        st.caption(f"Recorded results for **{scenario}**: delay {fmt(cached_saved(scenario, svc.file_version(scenario))['baseline']['average_delay_s'], 's')}")
        replay_panel(f"baseline {scenario}", lambda: svc.replay_config(cached_saved(scenario, svc.file_version(scenario)), "baseline"))

# ============================================================================
# PAGE: Optimization
# ============================================================================
elif page == "Optimization":
    ok, why = svc.sumo_available()
    with card("Simulation-Based Hill Climbing"):
        st.write("Searches for a vehicle distribution that minimizes the average delay. "
                 "Step size is 5% of demand, with at most 5 iterations and 25 SUMO evaluations. "
                 "It does not guarantee a global optimum.")
        st.caption(f"Active results: {run['evaluations']} evaluations, {run['iterations']} iteration(s). "
                   f"Stop reason: {run['stop_reason']}.")
        cfg = ss.get("live_config")
        if cfg:
            st.info(f"Live configuration (set on the Simulation page): {cfg.scenario_id}, "
                    f"{cfg.vehicle_count} vehicles, seed {cfg.seed}.")
        else:
            st.info("Live configuration: no live setup yet. Using the saved scenario's configuration.")
        if not ok:
            st.warning(f"Live optimization is disabled: {why}")
        if st.button("▶ Run Optimization (live, several minutes)", disabled=not ok or ss.running):
            ss.running = True
            try:
                config = cfg or svc.build_config(scenario, 42, None)
                folder = svc.new_run_folder(config)
                prog, log = st.progress(0.0), st.empty()
                rows = []
                with st.status("Running baseline in SUMO...", expanded=True) as status:
                    lb = ss.live_baseline
                    if lb and lb["config"] == config:
                        baseline = lb
                    else:
                        baseline = svc.run_live_baseline(config, folder)
                    st.write(f"Baseline delay {baseline['result'].average_delay_s:.2f} s "
                             f"(decision: {baseline['inference']['decision']})")
                    status.update(label="Running Hill Climbing (real SUMO evaluations)...")

                    def on_eval(n, alloc, res):
                        rows.append({"Evaluation": n, "Status": res.status, "Delay (s)": res.average_delay_s,
                                     "Clearance (s)": res.clearance_time_s})
                        prog.progress(min(n / 25, 1.0))
                        log.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

                    result = svc.run_live_optimization(config, baseline, folder, on_eval)
                    status.update(label="Optimization finished", state="complete")
                ss.live_run = result
                st.success(f"Done: {result['evaluations']} real evaluations. Choose 'Latest live run' in the sidebar.")
            except DashboardDataError as error:
                st.error(str(error))
            except Exception as error:
                st.error(f"Optimization failed ({type(error).__name__}): {error}")
            finally:
                ss.running = False

    with card("Search progress"):
        trace = [t for t in run["trace"] if "evaluation" in t and t.get("average_delay_s") is not None]
        if trace:
            ys = [t["average_delay_s"] for t in trace]
            best_so_far = [min(ys[:i + 1]) for i in range(len(ys))]
            fig = go.Figure([go.Scatter(x=[t["evaluation"] for t in trace], y=ys, mode="markers", name="Evaluated",
                                        marker_color=GREY),
                             go.Scatter(x=[t["evaluation"] for t in trace], y=best_so_far, name="Best so far",
                                        line_color=GREEN)])
            fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="Evaluation",
                              yaxis_title="Average delay (s)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No search trace available for this run.")

    table = svc.alternatives_table(run)
    with card("Alternatives"):
        f1, f2 = st.columns(2)
        decisions = f1.multiselect("Knowledge decision", sorted(table["Decision"].unique()),
                                   default=sorted(table["Decision"].unique()))
        sort_by = f2.selectbox("Sort by", ["Delay (s)", "Clearance (s)", "Travel time (s)", "ID"])
        shown = table[table["Decision"].isin(decisions)].sort_values(sort_by)
        st.dataframe(shown, hide_index=True, width="stretch", column_config={
            "Recommended": st.column_config.CheckboxColumn("Recommended")})
        st.caption(f"{len(shown)} of {len(table)} candidates shown. Route columns are vehicles per route.")

    with card("Decision selection"):
        ids = list(table["ID"])
        pick = st.selectbox("Alternative", ids, index=ids.index(selected_id),
                            format_func=lambda i: f"{i}{'  (algorithm recommendation)' if i == recommended_id else ''}")
        alt = svc.find_alternative(run, pick)
        issues = svc.capacity_issues(run["config"], alt["simulation"]["allocation_counts"])
        if issues:
            st.warning("Capacity warnings: " + " ".join(issues))
        if svc.is_selectable(alt):
            if st.button("Use this plan"):
                ss.selected[run["key"]] = pick
                st.rerun()
        else:
            st.error(f"{pick} cannot be approved: knowledge decision is "
                     f"'{alt['inference']['decision']}' and run status is '{alt['simulation']['status']}'.")
        st.success(f"Selected plan: **{selected_id}** "
                   f"({'matches' if selected_id == recommended_id else 'differs from'} the algorithm recommendation "
                   f"{recommended_id}). Acceptance is not a safety guarantee; the traffic manager decides.")

    with card("Side-by-side comparison"):
        c1, c2 = st.columns(2)
        a_id = c1.selectbox("Plan A", ids, index=ids.index(recommended_id), key="cmp_a")
        b_id = c2.selectbox("Plan B", ids, index=min(1, len(ids) - 1), key="cmp_b")
        A, B = svc.find_alternative(run, a_id)["simulation"], svc.find_alternative(run, b_id)["simulation"]
        if a_id == b_id:
            st.info("Both plans are identical. Select different alternatives for a meaningful comparison.")

        col_a = f"Plan A ({a_id})"
        col_b = f"Plan B ({b_id})"

        comp = pd.DataFrame({
            "Metric": [m[1] for m in svc.METRICS],
            col_a: [A[m[0]] for m in svc.METRICS],
            col_b: [B[m[0]] for m in svc.METRICS],
        })

        comp["B - A"] = comp[col_b] - comp[col_a]
        st.dataframe(comp, hide_index=True, width="stretch")
        fig = go.Figure([go.Bar(name=a_id, x=ROUTE_IDS, y=[A["allocation_counts"][r] for r in ROUTE_IDS], marker_color=GREEN),
                         go.Bar(name=b_id, x=ROUTE_IDS, y=[B["allocation_counts"][r] for r in ROUTE_IDS], marker_color=GREY)])
        fig.update_layout(barmode="group", height=260, margin=dict(l=0, r=0, t=10, b=0), yaxis_title="Vehicles",
                          paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")

# ============================================================================
# PAGE: Knowledge Base
# ============================================================================
elif page == "Knowledge Base":
    st.info(f"Showing plan **{selected_id}**. Change it on the Optimization page.")
    inf, expl = selected_alt["inference"], selected_alt["explanation"]
    c1, c2 = st.columns(2)
    with c1:
        with card("Explanation (Why?)"):
            dec = inf["decision"]
            (st.success if dec == "accept" else st.error if dec == "reject" else st.warning)(
                f"Knowledge decision: **{dec.upper()}**")
            st.markdown(f"**Summary:** {expl.get('summary', '-')}")
            st.markdown("**Fired rules:** " + (", ".join(inf["fired_rule_ids"]) or "none"))
            for step in inf["inference_trace"]:
                st.markdown(f"- `{step['rule_id']}`: if {', '.join(step['if_facts'])} → **{step['then_fact']}**  \n"
                            f"  {step['explanation']}")
            if expl.get("route_shifts"):
                shifts = pd.DataFrame(expl["route_shifts"]).T.reset_index(names="Route")
                st.dataframe(shifts, hide_index=True, width="stretch")
            for w in inf["warnings"] + expl.get("warnings", []) + selected_alt["simulation"]["warnings"]:
                st.warning(w)
    with c2:
        with card("Baseline decision"):
            bi = run["baseline_inference"]
            (st.error if bi["decision"] == "reject" else st.success)(f"Baseline: **{bi['decision'].upper()}**")
            for step in bi["inference_trace"]:
                st.markdown(f"- `{step['rule_id']}`: {step['explanation']}")
            if run["scenario"] == "high" and bi["decision"] == "reject":
                st.caption("The high-demand baseline exceeds modeled R1 capacity, so the search starts from a feasible plan.")
        with card("Risk analysis (selected plan, 5 sensitivity cases)"):
            risk_panel(selected_alt)

# ============================================================================
# PAGE: Results
# ============================================================================
elif page == "Results":
    with card("Before / after (active run)"):
        kpi_block(base, opt)
        st.dataframe(metric_rows(base, opt, run["baseline_details"], run["optimized_details"]),
                     hide_index=True, width="stretch")
        clr = opt["clearance_time_s"] - base["clearance_time_s"]
        if clr > 0:
            st.warning(f"Clearance time increases by {clr:.0f} s while average delay improves.")
        st.caption(f"{run['label']}. Average delay excludes insertion delay (reported separately).")
    with card("Parking lots (optimized run)"):
        lots = run["optimized_details"].get("per_lot", {})
        if lots:
            st.dataframe(pd.DataFrame(lots).T.reset_index(names="Lot"), hide_index=True, width="stretch")
    with card("All saved scenarios"):
        summary = cached_summary(max(svc.file_version(s) for s in svc.SCENARIOS))
        st.dataframe(summary.round(2), hide_index=True, width="stretch")
        st.caption("Pilot: modeled traffic, one seed, limited search budget. Most of the high-demand improvement "
                   "comes from replacing the infeasible baseline with a feasible starting plan.")
    with card("Replay"):
        replay_panel(f"optimized plan {selected_id}",
                     lambda: svc.replay_config(run, "optimized", selected_id))

# ============================================================================
# PAGE: Reports
# ============================================================================
elif page == "Reports":
    with card("Downloads"):
        st.write(f"Active run: **{run['scenario']}**, seed {run['seed']}, network {run['network_version']}, "
                 f"selected plan **{selected_id}**.")
        plan = svc.export_selected_plan(run, selected_id)
        c1, c2, c3 = st.columns(3)
        c1.download_button("⬇ Selected plan (JSON)", json.dumps(plan, indent=2),
                           f"selected_plan_{run['scenario']}_{selected_id}.json", "application/json")
        c2.download_button("⬇ All alternatives (CSV)", svc.alternatives_table(run).to_csv(index=False),
                           f"alternatives_{run['scenario']}.csv", "text/csv")
        c3.download_button("⬇ Baseline vs. optimized (JSON)", json.dumps(svc.export_comparison(run), indent=2),
                           f"comparison_{run['scenario']}.json", "application/json")
        st.json(plan, expanded=False)
        if plan["warnings"]:
            st.warning("Warnings included in the export: " + " | ".join(plan["warnings"]))