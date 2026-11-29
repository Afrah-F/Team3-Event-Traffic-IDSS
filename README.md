# Event Traffic Management IDSS

**ICS 487 – Intelligent Decision Support Systems | Team 3**




\


## 1. Project Overview

The Event Traffic Management Intelligent Decision Support System (IDSS) is designed to improve post-event traffic management by optimizing vehicle distribution across eight exit routes surrounding a stadium.

The system combines microscopic traffic simulation, simulation-based optimization, knowledge-based reasoning, and an interactive web dashboard to support traffic managers in evaluating and selecting suitable vehicle distributions.

Rather than enforcing a single solution, the IDSS provides multiple alternatives, performance comparisons, explanations, and risk assessments.

**The system recommends. The traffic manager decides.**

## 2. Project Objectives

- Reduce average vehicle delay.
- Reduce traffic congestion and queue lengths.
- Improve vehicle distribution across exit routes.
- Evaluate traffic management alternatives using SUMO.
- Provide transparent and explainable recommendations.
- Support human decision-making through an interactive dashboard.

## 3. Main Features

| #  | Feature                       | Description                                                               |
| -- | ----------------------------- | ------------------------------------------------------------------------- |
| 1  | Scenario Configuration        | Select predefined scenarios or enter custom vehicle demand.               |
| 2  | Traffic Simulation            | Execute real SUMO baseline simulations.                                   |
| 3  | Intelligent Optimization      | Generate candidate distributions using Hill Climbing.                     |
| 4  | Performance Dashboard         | Visualize traffic metrics and route allocations.                          |
| 5  | Before and After Comparison   | Compare baseline and optimized performance.                               |
| 6  | Alternative Comparison        | Compare candidate distributions and performance metrics.                  |
| 7  | Explainable AI                | Display inference rules and recommendation explanations.                  |
| 8  | Risk and Sensitivity Analysis | Evaluate changes in demand, capacity, and departure windows.              |
| 9  | Decision Selection            | Allow the traffic manager to select an accepted alternative.              |
| 10 | Results Export                | Download selected plans and experimental results in JSON and CSV formats. |

## 4. System Architecture

The system consists of four integrated modules:

**User Input → SUMO Simulation → Hill Climbing Optimization → Knowledge-Based Reasoning → Dashboard → Human Decision**

### Simulation Module

- Stadium traffic network.
- Four parking lots.
- Eight exit routes.
- Traffic signal configurations.
- Demand generation.
- Baseline performance evaluation.

### Optimization Module

- Simulation-Based Hill Climbing.
- TraCI-based evaluation.
- Feasibility constraints.
- Candidate generation.
- Performance-based recommendation.

### Knowledge Base Module

- Forward-chaining inference.
- Rule-based candidate validation.
- Explainable recommendations.
- Risk and sensitivity analysis.
- Capacity warnings.

### Dashboard Module

- Interactive scenario configuration.
- Live simulation and optimization.
- Performance visualization.
- Alternative comparison.
- Decision selection.
- SUMO GUI replay.
- Results export.

## 5. Technologies

| Technology       | Purpose                                  |
| ---------------- | ---------------------------------------- |
| Python           | System implementation and decision logic |
| SUMO             | Microscopic traffic simulation           |
| TraCI            | Python–SUMO communication                |
| Hill Climbing    | Vehicle distribution optimization        |
| Forward Chaining | Knowledge-based inference                |
| Streamlit        | Interactive web dashboard                |
| Plotly           | Interactive data visualization           |
| Pandas           | Data processing and analysis             |
| JSON and CSV     | Data exchange and results export         |
| Git and GitHub   | Version control and team collaboration   |
| unittest         | Automated software testing               |

## 6. Simulation Environment

| Parameter                        | Value                          |
| -------------------------------- | ------------------------------ |
| Stadium modeled seating capacity | 30,000                         |
| Parking lots                     | 4                              |
| Exit routes                      | 8                              |
| Network version                  | stadium-4lot-8gate-v1          |
| Departure window                 | 1800 seconds                   |
| Default random seed              | 42                             |
| Optimization step size           | 5% of vehicle demand           |
| Maximum iterations               | 5                              |
| Maximum candidate evaluations    | 25                             |
| Primary optimization objective   | Minimize average vehicle delay |

### Demand Scenarios

| Scenario |                                                Vehicles |
| -------- | ------------------------------------------------------: |
| Low      |                                                     400 |
| Medium   |                                                     800 |
| High     |                                                    1200 |
| Custom   | User-defined demand within modeled capacity constraints |

## 7. Experimental Results

### Recorded SUMO Experiments

| Metric                  |   Low | Medium |   High |
| ----------------------- | ----: | -----: | -----: |
| Vehicles                |   400 |    800 |   1200 |
| Baseline delay (s)      | 24.22 |  30.52 |  89.50 |
| Optimized delay (s)     | 23.87 |  29.70 |  35.32 |
| Delay reduction         | 1.44% |  2.66% | 60.53% |
| Baseline clearance (s)  |  1933 |   1935 |   2252 |
| Optimized clearance (s) |  1933 |   1937 |   1943 |
| Baseline mean queue     |  2.31 |   5.79 |  31.13 |
| Optimized mean queue    |  2.25 |   5.65 |  10.44 |
| Accepted alternatives   | 25/25 |  25/25 |  25/25 |

The high-demand scenario achieved the largest improvement in average delay. Most of this improvement resulted from replacing the infeasible baseline allocation with a feasible starting allocation.

The medium-demand scenario reduced average delay while increasing clearance time by two seconds.

### Live Custom-Demand Experiment

The dashboard was also tested using a newly executed simulation with 300 vehicles.

| Metric                  | Baseline | Optimized |
| ----------------------- | -------: | --------: |
| Average delay (s)       |  24.7614 |   24.6311 |
| Average travel time (s) | 107.7933 |  107.8967 |
| Clearance time (s)      |     1935 |      1935 |
| Mean queue              |   1.8083 |    1.7752 |
| Completed vehicles      |      300 |       300 |

The live experiment achieved a 0.53% reduction in average delay and a 1.83% reduction in mean queue.

## 8. Interactive Dashboard

The dashboard contains six main pages:

| Page           | Functionality                                                           |
| -------------- | ----------------------------------------------------------------------- |
| Dashboard      | Network visualization, route distribution, and performance indicators   |
| Simulation     | Scenario configuration and live baseline simulation                     |
| Optimization   | Hill Climbing, search progress, alternative comparison, and selection   |
| Knowledge Base | Inference rules, explanations, warnings, and risk analysis              |
| Results        | Baseline and optimized comparisons, parking statistics, and SUMO replay |
| Reports        | JSON and CSV downloads                                                  |

The dashboard supports both recorded pilot results and newly executed SUMO simulations.

### Original Design Concept

The following image represents the original conceptual dashboard design developed during the project planning stage.



The implemented Streamlit dashboard extends this concept with functional simulation, optimization, reasoning, and decision-support features.

## 9. Getting Started

### Prerequisites

- Python 3.12 development environment.
- SUMO installed.
- SUMO_HOME and PATH configured appropriately.
- Git.

### Clone the Repository

```bash
git clone https://github.com/Afrah-F/Team3-Event-Traffic-IDSS.git
cd Team3-Event-Traffic-IDSS
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows:

```cmd
.venv\Scripts\activate
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
python -m pip install -r dashboard/requirements.txt
```

### Verify SUMO

```bash
sumo --version
```

### Launch the Dashboard

```bash
python -m streamlit run dashboard/app.py
```

Open the following address in a browser:

[http://localhost:8501](http://localhost:8501)

## 10. How to Use the System

1. Open the Simulation page.
2. Select a demand scenario or enter a custom vehicle count.
3. Configure the random seed.
4. Run the baseline simulation.
5. Open the Optimization page.
6. Run Hill Climbing optimization.
7. Wait for candidate evaluations to complete.
8. Select Latest live run.
9. Compare the available alternatives.
10. Review knowledge-based explanations and risk assessments.
11. Select an accepted distribution.
12. Replay the selected plan in SUMO or export its results.

## 11. Project Structure

```text
Team3-Event-Traffic-IDSS/
├── .streamlit/
├── config/
├── dashboard/
│   ├── app.py
│   ├── services.py
│   └── requirements.txt
├── docs/
├── knowledge/
├── optimization/
├── results/
│   ├── simulation_baseline/
│   ├── stadium_optimization_low/
│   ├── stadium_optimization_medium/
│   ├── stadium_optimization_high/
│   └── stadium_integration_summary.json
├── shared/
│   └── schema.py
├── simulation/
├── tests/
├── .gitignore
└── README.md
```

New live simulation files are generated locally under `live_runs/` and are excluded from Git.

## 12. Testing and Validation

Run the complete automated test suite:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

### Validation Summary

| Test Category                                 | Result                       |
| --------------------------------------------- | ---------------------------- |
| Simulation, optimization, and knowledge tests | 59 passed                    |
| Dashboard service tests                       | 13 passed                    |
| Total automated tests                         | 72 passed                    |
| Recorded scenario integration                 | 3/3 passed                   |
| Recorded candidate validation                 | 75/75 accepted               |
| Manual dashboard feature tests                | 10/10 exercised successfully |
| Live custom-demand simulation                 | Passed                       |
| Live Hill Climbing integration                | Passed                       |
| Alternative selection                         | Passed                       |
| Identical alternative comparison              | Passed                       |
| SUMO GUI replay                               | Passed                       |
| JSON and CSV export                           | Passed                       |

Live dashboard testing included low-demand and custom-demand experiments. Medium and high demand were evaluated through the recorded integration experiments.

## 13. Team Responsibilities

| Member    | Responsibility                                                        |
| --------- | --------------------------------------------------------------------- |
| Student 1 | SUMO network, demand generation, and baseline simulation              |
| Student 2 | TraCI integration, Hill Climbing optimization, and system integration |
| Student 3 | Knowledge Base, reasoning, explainability, and risk analysis          |
| Student 4 | Streamlit dashboard, evaluation, and report coordination              |

All four modules have been implemented and integrated.

## 14. Documentation

- [Student 1 – Simulation](docs/Student1_Simulation.md)
- [Student 2 – Optimization](docs/Student2_Optimization.md)
- [Student 3 – Knowledge Base](docs/Student3_Rule_Inventory_and_Knowledge_Acquisition.md)
- [Student 4 – Dashboard](docs/Student4_Dashboard.md)
- [Final System Integration](docs/Stadium_Integration.md)

## 15. Limitations

- Traffic demand and route capacities are simulation assumptions rather than measured field data.
- Recorded experiments use one random seed and a limited evaluation budget.
- Hill Climbing does not guarantee a globally optimal solution.
- Increasing the evaluation budget increases computational time.
- Risk analysis provides preliminary capacity checks, not additional SUMO simulations.
- Knowledge-based acceptance does not guarantee operational safety.
- Average delay excludes departure insertion delay, which is reported separately.
- The dashboard network map is schematic; SUMO GUI provides actual simulation visualization.
- The sidebar scenario selector has a minor text contrast limitation.



## 16. Conclusion

The Event Traffic Management IDSS demonstrates how simulation-based optimization, knowledge-based reasoning, and interactive visualization can support post-event traffic management.

The system provides measurable performance improvements under modeled conditions, multiple candidate distributions, transparent explanations, and human-centered decision support.

**ICS 487 – Team 3 | King Fahd University of Petroleum and Minerals**
