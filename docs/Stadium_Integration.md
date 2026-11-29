# Team 3 — Stadium IDSS Integration

## 1. Integration Overview

The simulation, optimization, and knowledge-based reasoning modules have been successfully integrated using the stadium SUMO network.

### Integrated Components

- Student 1: SUMO network, demand generation, and baseline simulation.
- Student 2: Hill Climbing optimization, TraCI evaluation, and alternative generation.
- Student 3: Knowledge Base, forward-chaining inference, explainability, and risk analysis.

## 2. Simulation Configuration

- Network version: stadium-4lot-8gate-v1
- Parking lots: 4
- Exit routes: 8
- Departure window: 1800 seconds
- Random seed: 42
- SUMO version: 1.28.0
- Optimization step size: 5% of vehicle demand
- Evaluation budget: 25 candidates per scenario

## 3. Experimental Results

| Metric | Low (400) | Medium (800) | High (1200) |
|---|---:|---:|---:|
| Baseline delay (s) | 24.2228 | 30.5162 | 89.4998 |
| Optimized delay (s) | 23.8744 | 29.7036 | 35.3233 |
| Delay reduction | 1.44% | 2.66% | 60.53% |
| Baseline clearance (s) | 1933 | 1935 | 2252 |
| Optimized clearance (s) | 1933 | 1937 | 1943 |
| Baseline mean queue | 2.31 | 5.79 | 31.13 |
| Optimized mean queue | 2.25 | 5.65 | 10.44 |
| Accepted alternatives | 25/25 | 25/25 | 25/25 |

## 4. Testing and Validation

- 59 automated tests passed before the shared configuration update.
- All three stadium optimization experiments completed successfully.
- All 75 evaluated alternatives passed the defined knowledge-based acceptance checks.
- Recommendation explanations and risk analysis were generated successfully.
- Visual comparisons were performed using SUMO GUI.
- Relative SUMO configuration paths were introduced to improve portability.

## 5. Knowledge-Based Reasoning

The system validates candidate allocations against modeled capacity constraints and simulation reliability checks.

The original high-demand baseline was rejected because R1 exceeded its assumed capacity. The recommended allocation passed the defined checks.

Risk analysis identified that reducing the departure window by 25% could make the recommended high-demand allocation infeasible at R2 under the assumed capacity scaling model.

## 6. Dashboard Handoff

The dashboard should consume the following result directories:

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

The dashboard should allow users to compare alternatives, inspect performance metrics, review explanations and warnings, and select their preferred distribution.

## 7. Execution Commands

Run optimization:

```bash
python -m tests.stadium_optimization_test --scenario low
python -m tests.stadium_optimization_test --scenario medium
python -m tests.stadium_optimization_test --scenario high
```

Run knowledge integration:

```bash
python -m tests.stadium_knowledge_test
```

Run automated tests:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

Visualize the optimized high-demand scenario:

```bash
sumo-gui -c results/stadium_optimization_high/optimized/optimized.sumocfg
```

## 8. Limitations

- Traffic demand and road capacities are simulation assumptions, not measured field data.
- Experiments use one random seed and a limited evaluation budget.
- Hill Climbing does not guarantee a globally optimal solution.
- Most of the high-demand improvement comes from replacing the infeasible baseline with a feasible initial allocation.
- Average delay excludes vehicle insertion delay, which is reported separately.
- Risk analysis provides preliminary capacity checks rather than new SUMO simulations or operational safety guarantees.
- The medium-demand recommendation reduces average delay but increases clearance time by two seconds.

## 9. Remaining Work

- Student 4 dashboard integration.
- Dynamic scenario execution through the dashboard.
- End-to-end system testing.
- Final report and presentation.

The IDSS recommends alternatives. The traffic manager makes the final decision.