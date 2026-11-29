import json
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shared.schema import SimulationConfig
from knowledge.risk import analyze_risk

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results" / "optimization_test"
SCENARIOS_FILE = ROOT / "config" / "scenarios.json"

DARK = "#0f3d2e"
GREEN = "#2e7d4f"

NAV = {
    "Dashboard": "🏠",
    "Simulation": "🧪",
    "Optimization": "📈",
    "Knowledge Base": "📘",
    "Results": "📊",
    "Reports": "📄",
}

st.set_page_config(page_title="Event Traffic Management IDSS", layout="wide")

st.markdown(
    f"""
<style>
.stApp {{ background: #f4f6f4; }}
[data-testid="stSidebar"] {{ background: {DARK}; }}
[data-testid="stSidebar"] * {{ color: white !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {{ display: none; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{ padding: 8px 10px; border-radius: 8px; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background: rgba(255,255,255,0.15); }}
.card-title {{ background: {DARK}; color: white; padding: 8px 14px;
  border-radius: 8px 8px 0 0; font-weight: 600; margin-top: 10px; }}
.step {{ background: white; border: 1px solid #d5ddd7; border-radius: 8px;
  padding: 8px 10px; text-align: center; font-size: 13px; }}
.main-title {{ font-size: 38px !important; font-weight: 800 !important; color: {DARK}; margin-bottom: 0; }}
.sub-title {{ color: #444; margin-top: 0; }}
[data-testid="stElementToolbar"] {{ display: none; }}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    with open(RESULTS_DIR / "optimization_results.json", encoding="utf-8") as f:
        results = json.load(f)
    alternatives = pd.read_csv(RESULTS_DIR / "alternatives.csv")
    return results, alternatives


def scenario_names():
    try:
        data = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return ["custom"]
    if isinstance(data, dict):
        data = data.get("scenarios", data)
    if isinstance(data, dict):
        return list(data.keys()) or ["custom"]
    if isinstance(data, list):
        return [str(s.get("scenario_id", i)) if isinstance(s, dict) else str(s)
                for i, s in enumerate(data)] or ["custom"]
    return ["custom"]


def card(title):
    st.markdown(f'<div class="card-title">{title}</div>', unsafe_allow_html=True)
    return st.container(border=True)


def network_figure(alloc):
    fig = go.Figure()
    biggest = max(alloc.values())
    for i, (route, n) in enumerate(alloc.items()):
        a = math.radians(90 - 45 * i)  # R1 at top, then clockwise
        x1, y1 = 3 * math.cos(a), 3 * math.sin(a)
        fig.add_trace(go.Scatter(
            x=[math.cos(a), x1], y=[math.sin(a), y1], mode="lines",
            line=dict(color=GREEN, width=3 + 12 * n / biggest),
            hoverinfo="skip", showlegend=False))
        fig.add_annotation(x=x1 * 1.1, y=y1 * 1.1, text=f"<b>{route}</b><br>{n}",
                           showarrow=False, bgcolor=DARK, font=dict(color="white"), borderpad=4)
    fig.add_shape(type="circle", x0=-1, y0=-1, x1=1, y1=1,
                  fillcolor="#cfd8d2", line=dict(color=DARK, width=2))
    fig.add_annotation(x=0, y=0, text="<b>Stadium</b>", showarrow=False)
    fig.update_xaxes(visible=False, range=[-4, 4])
    fig.update_yaxes(visible=False, range=[-4, 4], scaleanchor="x")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=380,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


results, alternatives = load_data()
best = results["best_result"]
alloc = results["best_allocation"]
total = sum(alloc.values())

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 🚗 IDSS")
    page = st.radio("Navigation", list(NAV.keys()),
                    format_func=lambda p: f"{NAV[p]}  {p}",
                    label_visibility="collapsed")

# ---------- Header ----------
st.markdown('<p class="main-title">Event Traffic Management IDSS</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Intelligent Decision Support System for Post-Event Traffic</p>',
            unsafe_allow_html=True)
st.caption(f"Data source: {results['data_source']} | Network: {results['network_version']}")

if page != "Dashboard":
    st.info(f"The '{page}' page is not built yet.")
    st.stop()

col1, col2, col3 = st.columns([1.15, 1.0, 0.85])

# ---------- Column 1 ----------
with col1:
    with card("Stadium Traffic Network (8 Exit Routes)"):
        st.plotly_chart(network_figure(alloc), width="stretch")

    with card("Performance (Recommended Plan)"):
        a, b = st.columns(2)
        a.metric("Average Delay", f"{best['average_delay_s']:.2f} s")
        b.metric("Average Travel Time", f"{best['average_travel_time_s']:.2f} s")
        c, d = st.columns(2)
        c.metric("Clearance Time", f"{best['clearance_time_s']:.0f} s")
        d.metric("Mean Queue", f"{best['mean_queue_vehicles']:.2f} veh")

    with card("Delay by Alternative"):
        colors = [GREEN if r else "#b8c4bc" for r in alternatives["is_recommended"]]
        fig = go.Figure(go.Bar(
            x=alternatives["alternative_id"], y=alternatives["average_delay_s"],
            marker_color=colors, text=alternatives["average_delay_s"].round(2),
            textposition="outside"))
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0),
                          yaxis_title="Average delay (s)",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")

# ---------- Column 2 ----------
with col2:
    with card("Scenario & Simulation"):
        cfg = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
        counts = {k: v["vehicle_count"] for k, v in cfg["scenarios"].items()}
        CUSTOM = "custom (SUMO test run)"
        choice = st.selectbox("Event Scenario", [CUSTOM] + list(counts))
        if choice == CUSTOM:
            st.text_input("Total Vehicles", value=f"{best['departed_vehicles']:,}", disabled=True)
        else:
            st.text_input("Total Vehicles", value=f"{counts[choice]:,}", disabled=True)
            st.warning("No saved optimization results for this scenario yet. "
                       "The panels show the custom test run.")
        if st.button("▶ Run Simulation", width="stretch"):
            st.info("Live simulation is not connected yet. Showing saved SUMO results.")

    with card("Optimization Method"):
        st.markdown("**Simulation-Based Hill Climbing**")
        st.write("Searches for a vehicle distribution that minimizes the average delay.")
        st.caption(f"Iterations: {results['iterations']} | Evaluations: {results['evaluations']} "
                   f"| Stop reason: {results['stop_reason']}")

    with card("Baseline vs. IDSS (Improvement)"):
        st.info("Waiting for the baseline simulation result from Student 1.")

    with card("System Workflow (IDSS)"):
        steps = ["Input", "Simulate<br>SUMO + TraCI", "Optimize<br>Hill Climbing",
                 "Recommend<br>R1 - R8", "Support<br>Traffic manager"]
        html = ('<div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">'
                + "<span>→</span>".join(f'<div class="step">{s}</div>' for s in steps)
                + "</div>")
        st.markdown(html, unsafe_allow_html=True)

# ---------- Column 3 ----------
with col3:
    with card("Recommended Distribution (IDSS)"):
        dist = pd.DataFrame({
            "Route": list(alloc.keys()),
            "Assigned vehicles": list(alloc.values()),
            "Distribution": [v / total * 100 for v in alloc.values()],
        })
        st.dataframe(
            dist, hide_index=True, width="stretch",
            column_config={"Distribution": st.column_config.ProgressColumn(
                "Distribution", format="%.1f%%", min_value=0, max_value=100)})

    with card("Explanation (Why?)"):
        st.info("Will be connected to knowledge/explain.py (Student 3).")

    with card("Risk Analysis"):
        try:
            cfg = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
            config = SimulationConfig(
                scenario_id=best["scenario_id"],
                vehicle_count=best["departed_vehicles"],
                route_capacity=cfg["route_capacity"],
                departure_window_s=cfg["departure_window_s"],
                seed=best["seed"],
                network_version=results["network_version"],
            )
            risk = analyze_risk(config, alloc)

            def find_cases(node):
                if isinstance(node, dict):
                    if "capacity_feasible" in node:
                        yield node
                    else:
                        for v in node.values():
                            yield from find_cases(v)
                elif isinstance(node, (list, tuple)):
                    for v in node:
                        yield from find_cases(v)

            cases = list(find_cases(risk))
            for c in cases:
                icon = "✅" if c["capacity_feasible"] else "⚠️"
                st.write(f"{icon} **{c.get('scenario', 'case')}**: demand {c.get('demand_vehicles')} vehicles")
                if c.get("exceeded_routes"):
                    st.caption("Exceeded routes: " + ", ".join(c["exceeded_routes"]))
            if not cases:
                st.json(risk)
            st.caption("Preliminary capacity checks only (draft capacities, not verified). Needs SUMO evaluation.")
        except Exception as e:
            st.error(f"Risk analysis failed: {e}")