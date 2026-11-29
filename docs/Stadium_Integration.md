# Team 3 — Final Stadium IDSS Integration

## 1. Integration Overview

The Event Traffic Management Intelligent Decision Support System (IDSS) integrates traffic simulation, intelligent optimization, knowledge-based reasoning, and an interactive dashboard into a unified system for post-event traffic management.

### Integrated Components

- **Student 1 — Simulation:** SUMO stadium network, demand generation, route mapping, and baseline simulation.
- **Student 2 — Optimization:** Hill Climbing algorithm, TraCI evaluation, feasibility constraints, and alternative generation.
- **Student 3 — Knowledge Base:** Forward-chaining inference, explainability, recommendation validation, and risk analysis.
- **Student 4 — Dashboard:** Streamlit interface, live system execution, performance visualization, alternative comparison, decision selection, and results export.

## 2. System Architecture

The system follows the following workflow:

1. The user configures the traffic demand.
2. SUMO executes the baseline simulation.
3. Hill Climbing generates and evaluates candidate vehicle distributions.
4. The Knowledge Base validates the alternatives.
5. The system generates explanations and risk assessments.
6. The dashboard presents performance metrics and alternative distributions.
7. The traffic manager compares alternatives and selects a preferred plan.
8. The selected plan can be visualized in SUMO and exported.

## 3. Simulation Configuration

| Parameter | Value |
|---|---|
| Network version | stadium-4lot-8gate-v1 |
| Parking lots | 4 |
| Exit routes | 8 |
| Departure window | 1800 seconds |
| Default random seed | 42 |
| SUMO version | 1.28.0 |
| Optimization step size | 5% of vehicle demand |
| Maximum iterations | 5 |
| Maximum evaluations | 25 |
| Optimization objective | Minimize average vehicle delay |

The dashboard supports predefined demand scenarios and custom vehicle counts within the modeled capacity constraints.

## 4. Recorded Experimental Results

| Metric | Low (400) | Medium (800) | High (1200) |
|---|---:|---:|---:|
| Baseline delay (s) | 24.2228 | 30.5162 | 89.4998 |
| Optimized delay (s) | 23.8744 | 29.7036 | 35.3233 |
| Delay reduction | 1.44% | 2.66% | 60.53% |
| Baseline clearance (s) | 1933 | 1935 | 2252 |
| Optimized clearance (s) | 1933 | 1937 | 1943 |
| Baseline mean queue | 2.3068 | 5.7881 | 31.1319 |
| Optimized mean queue | 2.2504 | 5.6531 | 10.4354 |
| Accepted alternatives | 25/25 | 25/25 | 25/25 |

All three recorded optimization experiments completed successfully. All 75 evaluated alternatives passed the defined knowledge-based acceptance checks.

The high-demand scenario achieved the largest reduction in average delay. However, most of this improvement resulted from replacing the infeasible baseline allocation with a feasible starting allocation.

## 5. Live Dashboard Experiment

An additional custom-demand experiment was executed directly from the dashboard using 300 vehicles and random seed 42.

| Metric | Baseline | Optimized | Change |
|---|---:|---:|---:|
| Average delay (s) | 24.7614 | 24.6311 | -0.53% |
| Average travel time (s) | 107.7933 | 107.8967 | +0.10% |
| Clearance time (s) | 1935 | 1935 | 0% |
| Mean queue (vehicles) | 1.8083 | 1.7752 | -1.83% |
| Completed vehicles | 300 | 300 | 0% |

This experiment demonstrated that the dashboard can execute new SUMO simulations and optimization searches instead of only displaying recorded results.

A subsequent live regression experiment using 400 vehicles completed successfully after the final dashboard corrections and reproduced the previously recommended low-demand allocation.

## 6. Knowledge-Based Reasoning

The system validates candidate allocations against modeled capacity constraints and simulation reliability checks.

The original high-demand baseline was rejected because R1 exceeded its assumed capacity. The recommended allocation passed the defined checks.

The Knowledge Base provides:

- Forward-chaining inference.
- Rule activation traces.
- Candidate acceptance and rejection decisions.
- Recommendation explanations.
- Route allocation changes.
- Capacity warnings.
- Risk and sensitivity analysis.

Risk analysis identified that reducing the departure window by 25% could make the recommended high-demand allocation infeasible at R2 under the assumed capacity scaling model.

## 7. Dashboard Features

The final dashboard implements ten main features:

1. Scenario Configuration
2. Live Traffic Simulation
3. Intelligent Optimization
4. Performance Dashboard
5. Before and After Comparison
6. Alternative Comparison
7. Explainable AI
8. Risk and Sensitivity Analysis
9. User Decision Selection
10. Results Export

These features are organized into six pages:

- Dashboard
- Simulation
- Optimization
- Knowledge Base
- Results
- Reports

Users can select an accepted alternative that differs from the algorithm recommendation. The selected distribution can be replayed in SUMO GUI and exported.

## 8. Testing and Validation

| Test Category | Result |
|---|---|
| Simulation, optimization, and knowledge tests | 59 passed |
| Dashboard service tests | 13 passed |
| Total automated tests | 72 passed |
| Recorded scenario integration | 3/3 passed |
| Recorded alternative validation | 75/75 accepted |
| Manual dashboard feature testing | 10/10 exercised successfully |
| Custom live demand experiment | Passed |
| Final low-demand live regression | Completed |
| Identical alternative comparison | Passed |
| SUMO GUI replay | Passed |
| JSON and CSV export | Passed |

The final automated test suite completed successfully in 34.235 seconds on the integration owner's development environment.

Manual dashboard testing was performed by the integration owner. Live dashboard validation focused on low and custom demand, while medium and high demand were validated through recorded integration experiments.

## 9. Final Integration Improvements

- Introduced portable relative SUMO configuration paths.
- Updated the shared stadium network configuration.
- Standardized the delay reduction percentage.
- Corrected comparisons between identical alternatives.
- Improved simulation configuration state handling.
- Added completed-vehicle validation.
- Added feasibility validation for the recommended allocation.
- Separated live simulation files from recorded experimental results.
- Preserved the existing dashboard design.

## 10. Results and Data Sources

Recorded results are available in:

- `results/stadium_optimization_low/`
- `results/stadium_optimization_medium/`
- `results/stadium_optimization_high/`

Each directory contains:

- `comparison.json`
- `optimization_results.json`
- `knowledge_results.json`
- `alternatives.csv`
- `search_trace.json`
- Baseline and optimized simulation evidence.

The consolidated integration summary is available at:

`results/stadium_integration_summary.json`

New dashboard runs generate local simulation files under `live_runs/`, which is excluded from Git to prevent unnecessary generated files from being committed.

## 11. Installation and Execution

Install dependencies:

```bash
python -m pip install -r dashboard/requirements.txt
```

Verify SUMO installation:

```bash
sumo --version
```

Launch the dashboard:

```bash
python -m streamlit run dashboard/app.py
```

Open the dashboard at:

`http://localhost:8501`

Run the complete automated test suite:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

Run recorded scenario optimization experiments:

```bash
python -m tests.stadium_optimization_test --scenario low
python -m tests.stadium_optimization_test --scenario medium
python -m tests.stadium_optimization_test --scenario high
```

Run knowledge integration:

```bash
python -m tests.stadium_knowledge_test
```

Visualize the optimized high-demand scenario:

```bash
sumo-gui -c results/stadium_optimization_high/optimized/optimized.sumocfg
```

## 12. Limitations

- Traffic demand and road capacities are simulation assumptions, not measured field data.
- Recorded experiments use one random seed and a limited evaluation budget.
- Hill Climbing does not guarantee a globally optimal solution.
- Increasing the evaluation budget may improve search coverage but increases computational time.
- Average delay excludes vehicle insertion delay, which is reported separately.
- Risk analysis provides preliminary capacity checks rather than new SUMO simulations.
- Knowledge-based acceptance is not an operational safety guarantee.
- The medium-demand recommendation reduces average delay but increases clearance time by two seconds.
- The dashboard network map is schematic; actual traffic visualization is provided through SUMO GUI.
- The sidebar scenario selector has a minor text contrast limitation.

## 13. Project Status

The four core system components have been implemented, integrated, and tested on the final integration branch.

Remaining activities:

- Final README update.
- Final GitHub merge into the main branch.
- Final project report.
- Final presentation and demonstration preparation.

## 14. Conclusion

The integrated IDSS demonstrates how simulation-based optimization and knowledge-based reasoning can support post-event traffic management.

The system provides measurable performance comparisons, multiple candidate distributions, transparent explanations, and interactive decision support.

The IDSS recommends alternatives. The traffic manager retains responsibility for the final decision.