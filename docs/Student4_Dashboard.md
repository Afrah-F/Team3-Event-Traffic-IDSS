# Student 4 — Dashboard, Evaluation and Report Coordination

## 1. Overview

The Streamlit dashboard integrates the stadium simulation, Hill Climbing optimization, and knowledge-based reasoning modules into an interactive Intelligent Decision Support System (IDSS).

## 2. Installation and Execution

```bash
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

Live simulation and optimization require SUMO, TraCI, and the appropriate SUMO_HOME and PATH configuration.

Saved-result pages can operate without running SUMO.

## 3. Implemented Features

1. Scenario Configuration
2. Live SUMO Traffic Simulation
3. Hill Climbing Optimization
4. Performance Dashboard
5. Before and After Comparison
6. Alternative Comparison
7. Explainable AI
8. Risk and Sensitivity Analysis
9. User Decision Selection
10. Results Export

## 4. Dashboard Pages

- **Dashboard:** Stadium network, vehicle distribution, and performance indicators.
- **Simulation:** Scenario configuration, custom vehicle demand, and baseline simulation.
- **Optimization:** Live optimization, search progress, alternative comparison, and decision selection.
- **Knowledge Base:** Inference rules, explanations, warnings, and sensitivity analysis.
- **Results:** Performance comparisons, parking lot statistics, and SUMO GUI replay.
- **Reports:** JSON and CSV exports.

## 5. Project Structure

- `dashboard/app.py`: Interactive user interface.
- `dashboard/services.py`: Backend integration, validation, simulation, optimization, replay, and exports.
- `dashboard/requirements.txt`: Required dependencies.
- `tests/test_dashboard.py`: Dashboard service tests.
- `live_runs/`: Locally generated simulation files, excluded from Git.

## 6. Data Sources

Recorded pilot results are loaded from:

- `results/stadium_optimization_low/`
- `results/stadium_optimization_medium/`
- `results/stadium_optimization_high/`

The dashboard distinguishes recorded results from newly executed SUMO simulations.

## 7. Recorded Experimental Results

| Scenario | Vehicles | Baseline Delay (s) | Optimized Delay (s) | Reduction |
|---|---:|---:|---:|---:|
| Low | 400 | 24.2228 | 23.8744 | 1.44% |
| Medium | 800 | 30.5162 | 29.7036 | 2.66% |
| High | 1200 | 89.4998 | 35.3233 | 60.53% |

## 8. Live Dashboard Validation

A custom-demand experiment was successfully executed directly from the dashboard using 300 vehicles and random seed 42.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Average delay (s) | 24.7614 | 24.6311 |
| Average travel time (s) | 107.7933 | 107.8967 |
| Clearance time (s) | 1935 | 1935 |
| Mean queue (vehicles) | 1.8083 | 1.7752 |
| Completed vehicles | 300 | 300 |

The experiment achieved a 0.53% reduction in average delay and a 1.83% reduction in mean queue, with a small increase in average travel time.

A subsequent live low-demand experiment with 400 vehicles also completed successfully after the final dashboard corrections.

## 9. Testing and Validation

- Dashboard service tests: 13 passed.
- Full project automated tests: 72 passed.
- Recorded pilot alternatives: 75 passed knowledge-based acceptance checks.
- All ten dashboard features were manually exercised by the integration owner.
- Live SUMO and Hill Climbing integration verified.
- Custom vehicle demand verified.
- Alternative selection and comparison verified.
- Knowledge explanations and risk analysis verified.
- SUMO GUI replay and results export verified.

Run automated tests using:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## 10. Final Integration Improvements

- Standardized the delay reduction percentage.
- Corrected comparisons between identical alternatives.
- Improved simulation configuration state handling.
- Added completed-vehicle validation.
- Added feasibility validation for the recommended allocation.
- Preserved the existing dashboard design.

## 11. Limitations

- Traffic demand and capacities are modeling assumptions, not measured field data.
- Hill Climbing uses a limited search budget and does not guarantee a global optimum.
- Risk analysis provides preliminary capacity checks rather than additional SUMO simulations.
- Knowledge-based acceptance is not an operational safety guarantee.
- Average delay excludes departure insertion delay, which is reported separately.
- The dashboard network map is schematic; SUMO GUI provides the actual simulation visualization.
- Most of the high-demand improvement results from replacing the infeasible baseline with a feasible starting allocation.
- Live dashboard validation focused on low and custom demand; medium and high scenarios were validated through recorded integration experiments.
- The sidebar scenario selector has a minor text contrast limitation.

The system supports human decision-making. The traffic manager retains responsibility for the final distribution selection.