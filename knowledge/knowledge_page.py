"""Clear Streamlit presentation of the team's existing knowledge-based IDSS.

Designed for ICS 487 demonstration. Does NOT replace the production rules,
forward-chaining inference, or simulation results. Requires Streamlit.

Use: render_knowledge_page(config, baseline_result, optimized_result,
                           plan_name="Option_1")
All inputs must be real SimulationConfig / SimulationResult objects from shared.schema.
"""

import streamlit as st
from knowledge.inference import evaluate_facts
from knowledge.explain import explain_recommendation
from knowledge.risk import analyze_risk
from knowledge.rules import RULES


def _section(title, description):
    st.markdown(f"### {title}")
    st.caption(description)


def render_knowledge_page(config, baseline_result, selected_result, plan_name="Selected plan"):
    """Single-column Knowledge Base page using existing Student 3 modules.

    config: SimulationConfig for selected scenario
    baseline_result: SimulationResult from the comparable baseline run
    selected_result: SimulationResult for option currently selected in dashboard
    """
    st.title("Knowledge Base | Is this traffic plan reliable?")
    st.write(
        "The optimizer proposes a plan. The Knowledge Base **checks the rules, "
        "explains the evidence, and warns about risks**. The traffic manager "
        "makes the final decision."
    )
    st.caption(f"Reviewing: {plan_name} · Scenario: {config.scenario_id} · "
               f"{config.vehicle_count:,} vehicles")

    # SECTION 1: single decision rather than separate baseline/selected boxes.
    analysis = evaluate_facts(config, selected_result.allocation_counts, selected_result)
    decision = analysis["decision"]
    _section("1. Can we trust this plan?", "Rule-based assessment of the selected plan")
    if decision == "accept":
        st.success("ACCEPT FOR CONSIDERATION — The plan passed all defined checks.")
        st.write("Its vehicle allocation is valid and its simulation evidence is complete. "
                 "**Accept does not mean best, risk-free, or approved for real roads.**")
    elif decision == "review":
        st.warning("NEEDS REVIEW — More or more reliable simulation evidence is required.")
        st.write("The manager should request additional evidence before using this plan.")
    else:
        st.error("REJECT — The proposed allocation violates at least one required rule.")
        st.write("The plan must be corrected before it is considered.")

    # SECTION 2: map technical facts to human-readable checks.
    _section("2. Why did the Knowledge Base decide this?",
             "Three checks explain the outcome without requiring Python knowledge")
    memory = set(analysis["working_memory"])
    invalid = {"invalid_route_counts", "allocation_total_wrong",
               "insufficient_total_capacity", "route_over_capacity"}
    simulation = {"simulation_missing", "simulation_not_successful",
                  "result_mismatch"}
    completeness = {"trips_incomplete", "metrics_missing",
                    "vehicle_counts_inconsistent"}
    check_groups = [
        ("Vehicle allocation", invalid,
         "Vehicles must be allocated across R1–R8 within the assumed capacities."),
        ("Simulation validity", simulation,
         "The simulation must have succeeded and match the chosen scenario and plan."),
        ("Result completeness", completeness,
         "Vehicles and key performance metrics must be complete and consistent."),
    ]
    for heading, triggers, explanation in check_groups:
        found = triggers & memory
        mark = "⚠️ Needs attention" if found else "✓ Passed"
        st.markdown(f"**{heading} — {mark}**")
        st.caption(explanation)
    if analysis["warnings"]:
        st.markdown("**Issues found:**")
        for warning in dict.fromkeys(analysis["warnings"]):
            st.write("• " + warning)

    # SECTION 3: optional honest evidence of quality.
    _section("3. How does the selected plan compare?",
             "Measured simulation outcomes, not knowledge rules or invented estimates")
    comparison = explain_recommendation(baseline_result, selected_result)
    comp = comparison["comparison"]
    if not comp:
        st.info("A fair before/after comparison is not available: " + comparison["summary"])
    else:
        before = comp["baseline_delay_s"]
        after = comp["optimized_delay_s"]
        delta = comp["delay_change_s"]
        st.metric("Baseline average delay", f"{before:.2f} s")
        st.metric("Selected plan average delay", f"{after:.2f} s",
                  delta=f"{delta:+.2f} s vs baseline", delta_color="inverse")
        if delta < 0:
            st.success(f"Selected plan has {abs(delta):.2f} s lower simulated average delay.")
        elif delta > 0:
            st.warning(f"Selected plan has {delta:.2f} s higher simulated average delay.")
        else:
            st.info("Both plans have equal simulated average delay.")
        st.caption("Comparison uses actual reported delay values. No 1-second tolerance is applied.")
        if comp["clearance_change_s"] is not None:
            change = comp["clearance_change_s"]
            st.caption(f"Clearance-time difference: {change:+.2f} s (selected minus baseline).")
        for warning in comparison["warnings"]:
            if "trade-off" in warning.lower():
                st.warning("Trade-off: delay and clearance time move in opposite directions.")
        with st.expander("See route allocation changes"):
            changed = [
                {"Route": r, "Before": row["before"], "Selected": row["after"],
                 "Change": row["change"]}
                for r, row in comparison["route_shifts"].items()
                if row["change"] != 0
            ]
            if changed:
                st.dataframe(changed, hide_index=True, use_container_width=True)
            else:
                st.write("No route allocation changes.")

    # SECTION 4: simple top-level stress-test summary; all assumptions disclosed.
    _section("4. What could go wrong if conditions change?",
             "Capacity-based what-if checks, not additional SUMO runs")
    try:
        risk = analyze_risk(config, selected_result.allocation_counts)
    except ValueError as exc:
        st.error("Cannot run sensitivity analysis on this allocation: " + str(exc))
    else:
        cases = risk["cases"]
        failed = [c for c in cases if not c["capacity_feasible"]]
        st.metric("Capacity checks passed", f"{len(cases) - len(failed)} of {len(cases)}")
        if failed:
            st.warning(f"{len(failed)} of {len(cases)} stress scenarios violated the "
                       "assumed capacity limits. These need review.")
        else:
            st.success("All five tested capacity scenarios passed the preliminary checks.")
        names = {
            "demand_plus_10%": "10% more vehicles",
            "demand_plus_20%": "20% more vehicles",
            "R1_capacity_minus_20%": "R1 capacity falls 20%",
            "departure_window_x_0.75": "Departure window shortened by 25%",
            "departure_window_x_1.25": "Departure window extended by 25%",
        }
        for case in cases:
            title = names.get(case["scenario"], case["scenario"].replace("_", " "))
            outcome = "✓ Capacity check passed" if case["capacity_feasible"] else "⚠ Capacity exceeded"
            st.markdown(f"**{title}:** {outcome}")
            if not case["capacity_feasible"]:
                routes = ", ".join(case["exceeded_routes"])
                if routes:
                    st.caption(f"Affected route(s): {routes}. Reallocate vehicles or reassess capacity.")
                else:
                    st.caption("Total modeled route capacity is insufficient.")
        st.caption("Important assumption: departure-window scenarios scale modeled "
                   "capacity linearly with window length. The team must verify this. "
                   "These are **not** new traffic simulations or safety guarantees.")

    # Technical material still available to professor without cluttering demo.
    with st.expander("How it works — production rules & forward chaining (ICS 487)"):
        st.write("**Facts → IF–THEN rules → forward chaining → decision.** "
                 "The inference engine fires matching rules and gives rejection "
                 "priority over review and acceptance.")
        st.write("**Rules fired:** " + (", ".join(analysis["fired_rule_ids"]) or "None"))
        if analysis["inference_trace"]:
            steps = []
            for step in analysis["inference_trace"]:
                steps.append({"Rule": step["rule_id"],
                              "IF (facts)": ", ".join(step["if_facts"]),
                              "THEN": step["then_fact"]})
            st.dataframe(steps, hide_index=True, use_container_width=True)
        st.write("**Working-memory facts:** " + ", ".join(analysis["working_memory"]))
        st.caption(f"Knowledge base: {len(RULES)} production/meta-rules, "
                   "separate from the optimization algorithm.")

    st.caption("Decision support only. The traffic manager reviews recommendations; "
               "the system does not control real roads.")
