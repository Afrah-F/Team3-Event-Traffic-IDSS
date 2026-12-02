# Event Traffic Management IDSS

**ICS 487 – Intelligent Decision Support Systems**

**Team 3 | King Fahd University of Petroleum and Minerals (KFUPM)**

![Python](https://img.shields.io/badge/Python-3.12-blue)
![SUMO](https://img.shields.io/badge/SUMO-Traffic%20Simulation-green)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red)
![Algorithm](https://img.shields.io/badge/Algorithm-Hill%20Climbing-orange)

## 1. Project Overview

The Event Traffic Management Intelligent Decision Support System (IDSS) is designed to improve post-event traffic management by optimizing vehicle distribution across eight exit routes surrounding a stadium.

The system integrates microscopic traffic simulation, simulation-based optimization, knowledge-based reasoning, and an interactive web dashboard to support traffic managers in evaluating and selecting suitable traffic distribution plans.

Users can configure traffic demand and maximum vehicle speed, execute SUMO simulations, generate alternative distributions, compare performance metrics, inspect intelligent explanations, assess potential risks, and export comprehensive Excel reports.

**The system recommends. The traffic manager decides.**

## 2. Team Members and Contributions

| Team Member | Role | Contributions |
|---|---|---|
| Ghalaa Alshahrani | Simulation Developer | SUMO stadium network, parking lots, exit routes, traffic generation, baseline simulation, and performance measurement. |
| Afrah Mohammed Gali | Optimization Developer & System Integration Lead | Simulation-Based Hill Climbing, TraCI integration, feasibility constraints, alternative generation, full system integration, debugging, automated testing, end-to-end validation, final dashboard refinements, GitHub branch management, and technical documentation. |
| Aljawharah Aljurbua | Knowledge Base Developer | Production rules, forward-chaining inference, explainable AI, candidate validation, risk and sensitivity analysis, and Knowledge Base interface redesign. |
| Reham Alsubhy | Dashboard Developer | Streamlit dashboard development, interactive visualization, performance comparison, alternative selection, reporting, and evaluation coordination. |

### System Integration led by Afrah



## 3. Project Objectives

- Reduce average vehicle delay.
- Reduce traffic congestion and queue lengths.
- Improve vehicle distribution across stadium exit routes.
- Evaluate alternative traffic plans through SUMO simulations.
- Provide transparent and explainable recommendations.
- Identify potential risks under changing traffic conditions.
- Support interactive and human-centered decision-making.

## 4. Main Features

| # | Feature | Description |
|---|---|---|
| 1 | Scenario Configuration | Configure traffic demand, number of vehicles, and maximum vehicle speed. |
| 2 | Live Traffic Simulation | Execute baseline traffic simulations using SUMO. |
| 3 | Intelligent Optimization | Generate and evaluate up to 15 candidate distributions using Hill Climbing. |
| 4 | Performance Dashboard | Visualize traffic performance indicators and vehicle distributions. |
| 5 | Before and After Comparison | Compare baseline and optimized traffic performance. |
| 6 | Alternative Comparison | Compare candidate distributions and their performance metrics. |
| 7 | Explainable AI | Explain knowledge-based decisions and numerical performance differences. |
| 8 | Risk and Sensitivity Analysis | Evaluate potential capacity issues under changing traffic conditions. |
| 9 | Decision Selection | Allow the traffic manager to select an accepted distribution based on operational priorities. |
| 10 | Excel Report Export | Download a consolidated workbook containing experimental results, alternatives, selected plans, and risk analysis. |

## 5. System Architecture

The system consists of four integrated modules.

**User Input → SUMO Simulation → Hill Climbing Optimization → Knowledge-Based Reasoning → Interactive Dashboard → Human Decision**

### 5.1 Simulation Module

- Microscopic stadium traffic simulation.
- Four parking lots.
- Eight exit routes.
- Traffic signal configurations.
- Vehicle demand generation.
- Configurable maximum vehicle speed.
- Baseline performance evaluation.
- SUMO GUI visualization.

### 5.2 Optimization Module

- Simulation-Based Hill Climbing.
- TraCI-based candidate evaluation.
- Route capacity constraints.
- Feasible initial allocation generation.
- Alternative traffic distribution generation.
- Live evaluation table.
- Performance-based recommendation.
- Verification of the recommended distribution.

### 5.3 Knowledge Base Module

- Production rules.
- Forward-chaining inference.
- Candidate validity checks.
- Simulation reliability checks.
- Candidate acceptance and rejection decisions.
- Explainable recommendations.
- Direct numerical performance comparisons without a tolerance threshold.
- Risk and sensitivity analysis.
- Capacity warnings.
- Transparent reasoning traces.

### 5.4 Dashboard Module

- Simplified navigation.
- Interactive scenario configuration.
- Live simulation and optimization.
- Traffic network visualization.
- Performance indicators.
- Alternative comparison and selection.
- User-friendly knowledge explanations.
- SUMO GUI replay.
- Excel report export.

## 6. Technologies

| Technology | Purpose |
|---|---|
| Python | System implementation and decision logic |
| SUMO | Microscopic traffic simulation |
| TraCI | Python–SUMO communication |
| Hill Climbing | Vehicle distribution optimization |
| Forward Chaining | Knowledge-based inference |
| Streamlit | Interactive web dashboard |
| Plotly | Interactive data visualization |
| Pandas | Data processing and analysis |
| OpenPyXL | Excel workbook generation |
| JSON and CSV | Internal data exchange and experimental records |
| Git and GitHub | Version control and team collaboration |
| unittest | Automated software testing |

## 7. Simulation Environment

| Parameter | Value |
|---|---|
| Parking lots | 4 |
| Exit routes | 8 |
| Network version | stadium-4lot-8gate-v1 |
| Departure window | 1800 seconds |
| Default random seed | 42 |
| Optimization step size | 5% of vehicle demand |
| Maximum optimization iterations | 5 |
| Maximum candidate evaluations for live runs | 15 |
| Primary optimization objective | Minimize average vehicle delay |
| Default dashboard maximum vehicle speed | 40 km/h |
| Configurable maximum vehicle speed | 5–120 km/h |

The maximum vehicle speed represents a vehicle-level speed limit. Actual driving speeds remain subject to road speed limits, traffic signals, congestion, and SUMO vehicle behavior.

### 7.1 Traffic Demand Scenarios

| Scenario | Demand Range | Default Vehicle Count |
|---|---:|---:|
| Low | 1–400 vehicles | 400 |
| Medium | 401–800 vehicles | 800 |
| High | 801–1200 vehicles | 1200 |

The displayed ranges provide guidance for traffic scenario selection.

Users can specify the required number of vehicles using the **Number of Vehicles** field, subject to modeled capacity constraints.

Entering zero uses the default vehicle count of the selected scenario.

### 7.2 Stadium Network

The stadium network consists of:

- Four parking lots: P1–P4.
- Eight exit routes: R1–R8.
- Connecting roads and intersections.
- Traffic signals.
- Modeled route capacity constraints.

Vehicles originate from the parking lots and are assigned to exit routes according to the selected distribution.

The optimization algorithm improves vehicle allocation across the eight exit routes rather than changing the initial parking lot occupancy.

## 8. Optimization Method

The system uses Simulation-Based Hill Climbing to search for vehicle distributions that minimize average vehicle delay.

### Optimization Workflow

1. Generate the baseline vehicle distribution.
2. Execute the baseline SUMO simulation.
3. Establish a feasible starting allocation.
4. Generate neighboring allocations by transferring vehicles between exit routes.
5. Validate allocations against modeled capacity constraints.
6. Evaluate candidate distributions using SUMO and TraCI.
7. Retain the best solution found according to the optimization objective.
8. Continue until the stopping conditions are reached.
9. Verify the recommended distribution.
10. Present evaluated alternatives to the traffic manager.

### Optimization Parameters

```python
MAX_EVALUATIONS = 15
```

The live optimization configuration uses:

- Maximum candidate evaluations: 15.
- Maximum iterations: 5.
- Step size: 5% of vehicle demand.
- Objective function: Average vehicle delay.

The evaluation budget is configurable in:

`dashboard/services.py`

The evaluation limit balances computational efficiency and search coverage because every candidate requires an actual SUMO simulation.

The algorithm may terminate before reaching the maximum number of evaluations.

Hill Climbing does not guarantee a globally optimal solution.

## 9. Interactive Dashboard

The final dashboard contains five main pages.

| Page | Functionality |
|---|---|
| Dashboard | Stadium network visualization, selected vehicle distribution, and performance indicators |
| Simulation | Traffic scenario configuration, vehicle count, maximum vehicle speed, baseline simulation, and SUMO replay |
| Optimization | Hill Climbing execution, live evaluation table, alternative comparison, decision selection, SUMO replay, and performance results |
| Knowledge Base | Knowledge-based decisions, reasoning explanations, performance comparisons, and risk analysis |
| Reports | Consolidated Excel workbook download |

### 9.1 Dashboard

The Dashboard page provides an overview of the active traffic management plan.

It displays:

- Stadium network schematic.
- Vehicle distribution across eight exit routes.
- Assigned vehicles and route capacities.
- System workflow.
- Baseline and optimized performance indicators.
- Average delay comparison by exit route.

### 9.2 Simulation

The Simulation page allows users to configure:

- Traffic scenario.
- Number of vehicles.
- Maximum vehicle speed in km/h.

Users can execute a baseline simulation and inspect:

- Average vehicle delay.
- Average travel time.
- Clearance time.
- Mean queue length.
- Completed vehicles.
- Baseline knowledge decision.

The SUMO replay uses the vehicle distribution and configuration of the executed simulation.

### 9.3 Optimization

The Optimization page executes the Hill Climbing algorithm using the active simulation configuration.

During execution, the dashboard displays a live evaluation table containing:

| Column | Description |
|---|---|
| Evaluation | Candidate evaluation number |
| Status | Simulation execution status |
| Delay (s) | Average vehicle delay |
| Clearance (s) | Time required for all modeled vehicles to complete their trips |

After execution, users can:

- Inspect the generated alternatives.
- Sort alternatives by performance metrics.
- Filter alternatives by knowledge decision.
- Identify the algorithm recommendation.
- Compare two alternative distributions.
- Select an accepted traffic plan.
- Replay the selected plan in SUMO GUI.
- Review baseline and optimized performance.
- Inspect parking lot statistics.

The recommended plan is selected according to the optimization objective. However, the traffic manager can choose another accepted alternative based on different priorities.

### 9.4 Knowledge Base

The redesigned Knowledge Base page presents intelligent reasoning in a user-friendly format.

It addresses four main questions:

1. Can we trust this plan?
2. Why did the Knowledge Base make this decision?
3. How does the selected plan compare with the baseline?
4. What could go wrong if conditions change?

The page provides:

- Candidate acceptance or rejection.
- Vehicle allocation validity checks.
- Simulation reliability checks.
- Performance explanations.
- Route allocation changes.
- Risk and sensitivity analysis.
- Activated production rules.
- Forward-chaining inference details.

Performance explanations use direct numerical comparisons without a tolerance threshold.

An accepted candidate has passed the defined knowledge-based checks. Acceptance does not guarantee global optimality, statistical significance, or operational safety.

### 9.5 Reports

The Reports page provides a single Excel report download.

The workbook contains four worksheets:

| Worksheet | Contents |
|---|---|
| Summary | Simulation configuration and baseline versus optimized performance |
| Alternatives | Evaluated traffic distribution alternatives |
| Selected Plan | Selected vehicle allocation, performance metrics, explanations, and warnings |
| Risk Analysis | Sensitivity cases and potential capacity issues |

The final user-facing report format is `.xlsx`.

JSON and CSV files remain available internally for experimental records and system integration.

## 10. Performance Evaluation

The system evaluates traffic distributions using the following performance metrics.

| Metric | Definition |
|---|---|
| Average Delay | Mean vehicle time loss measured by SUMO |
| Average Travel Time | Mean duration of completed vehicle trips |
| Clearance Time | Time from event release until the final modeled vehicle completes its trip |
| Mean Queue | Average number of halting vehicles across the modeled network |
| Completed Vehicles | Number of vehicles that successfully completed their trips |
| Insertion Delay | Additional delay experienced before vehicles enter the simulated network |

### Historical Experimental Results

Earlier integration experiments demonstrated the following reductions in average vehicle delay:

| Scenario | Vehicles | Baseline Delay (s) | Optimized Delay (s) | Reduction |
|---|---:|---:|---:|---:|
| Low | 400 | 24.22 | 23.87 | 1.44% |
| Medium | 800 | 30.52 | 29.70 | 2.66% |
| High | 1200 | 89.50 | 35.32 | 60.53% |

These results were obtained using an earlier optimization configuration and are retained as historical experimental evidence.

The high-demand scenario achieved the largest improvement, primarily because the original baseline allocation exceeded the modeled capacity of R1.

The medium-demand scenario reduced average delay while increasing clearance time by two seconds.

### Final Evaluation Configuration

The final live dashboard uses a maximum of 15 candidate evaluations and configurable maximum vehicle speed.

The low-, medium-, and high-demand experiments must be rerun under this configuration before reporting updated numerical results.

New results depend on:

- Vehicle demand.
- Maximum vehicle speed.
- Initial route allocation.
- Network configuration.
- Search budget.
- Traffic conditions.

The system does not assume that historical experimental results will be reproduced under a different configuration.

## 11. Risk and Sensitivity Analysis

The system evaluates five potential changes in traffic conditions:

| Risk Scenario | Description |
|---|---|
| Demand +10% | Increase vehicle demand by 10%. |
| Demand +20% | Increase vehicle demand by 20%. |
| R1 Capacity −20% | Reduce the modeled capacity of exit route R1. |
| Departure Window −25% | Reduce the available departure period by 25%. |
| Departure Window +25% | Increase the available departure period by 25%. |

The Knowledge Base identifies potential route capacity violations and presents appropriate warnings.

These checks are preliminary assessments based on modeled capacity assumptions rather than additional SUMO simulations.

## 12. Getting Started

### 12.1 Prerequisites

- Python 3.12 recommended.
- SUMO installed.
- SUMO_HOME configured.
- SUMO executables available through PATH.
- Git.
- A web browser.

### 12.2 Clone the Repository

```bash
git clone https://github.com/Afrah-F/Team3-Event-Traffic-IDSS.git
cd Team3-Event-Traffic-IDSS
```

If the repository is already cloned, update the local copy:

```bash
git switch main
git pull origin main
```

### 12.3 Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate the environment on Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

Activate the environment on Linux or macOS:

```bash
source .venv/bin/activate
```

### 12.4 Install Dependencies

```bash
python -m pip install -r optimization/requirements.txt
python -m pip install -r dashboard/requirements.txt
```

### 12.5 Verify SUMO Installation

```bash
sumo --version
```

### 12.6 Launch the Dashboard

```bash
python -m streamlit run dashboard/app.py
```

Open the following address in a web browser:

http://localhost:8501

Keep the terminal running while using the dashboard.

## 13. How to Use the System

### Step 1 — Configure Traffic Demand

Open the Simulation page.

Select a traffic scenario and configure the number of vehicles and maximum vehicle speed.

### Step 2 — Run Baseline Simulation

Click **Run Simulation**.

Wait for the simulation to complete and inspect the resulting performance metrics.

The baseline traffic distribution can also be visualized using SUMO GUI.

### Step 3 — Run Optimization

Open the Optimization page and click **Run Optimization**.

The system executes Hill Climbing and evaluates up to 15 candidate distributions.

The live evaluation table displays the measured simulation results during execution.

### Step 4 — Compare Alternatives

Inspect the Alternatives table.

Sort candidates according to the preferred performance metric.

Use the side-by-side comparison feature to compare two traffic distributions.

### Step 5 — Select a Traffic Plan

Use the Decision Selection section to choose an accepted alternative.

Click **Use this plan** to confirm the selection.

The traffic manager can select the algorithm recommendation or another accepted distribution.

### Step 6 — Visualize the Selected Plan

Use the SUMO GUI replay feature on the Optimization page.

The simulation represents the selected vehicle distribution and its associated configuration.

### Step 7 — Review Knowledge-Based Reasoning

Open the Knowledge Base page.

Inspect the selected plan's acceptance decision, reasoning, performance explanation, and risk assessment.

### Step 8 — Export the Report

Open the Reports page and click **Download Excel Report**.

The downloaded workbook contains the active experimental results and selected traffic management plan.

## 14. Project Structure

```text
Team3-Event-Traffic-IDSS/
├── .streamlit/
├── config/
│   └── scenarios.json
├── dashboard/
│   ├── app.py
│   ├── services.py
│   └── requirements.txt
├── docs/
├── knowledge/
│   ├── explain.py
│   ├── inference.py
│   ├── knowledge_page.py
│   ├── risk.py
│   └── rules.py
├── optimization/
│   ├── constraints.py
│   ├── hill_climbing.py
│   ├── traci_runner.py
│   └── requirements.txt
├── results/
│   ├── simulation_baseline/
│   ├── stadium_optimization_low/
│   ├── stadium_optimization_medium/
│   ├── stadium_optimization_high/
│   └── stadium_integration_summary.json
├── shared/
│   └── schema.py
├── simulation/
│   ├── stadium_sim.py
│   ├── network.net.xml
│   ├── stadium.add.xml
│   ├── route_mapping.json
│   └── gui-settings.xml
├── tests/
├── .gitignore
└── README.md
```

New live simulation files are generated locally under `live_runs/` and excluded from Git.

Recorded experimental results are preserved separately.

## 15. Testing and Validation

Run the automated test suite using:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

### System Validation

The integration process included:

- SUMO network validation.
- Baseline simulation testing.
- Hill Climbing optimization testing.
- Route allocation feasibility checks.
- Knowledge Base inference testing.
- Recommendation explanation testing.
- Risk and sensitivity analysis testing.
- Dashboard integration testing.
- Custom vehicle demand testing.
- Alternative comparison and selection testing.
- Identical alternative comparison testing.
- SUMO GUI replay testing.
- Results export testing.

The initial integrated system successfully passed 72 automated tests.

Subsequent refinements introduced configurable vehicle speed, a redesigned Knowledge Base interface, Excel reporting, and a reduced live optimization evaluation budget.

The automated test suite and live dashboard workflow should be executed after updating the repository to verify the latest version.

## 16. Final System Refinements

The final system refinements include:

- Simplified sidebar navigation.
- Removal of unnecessary navigation icons.
- Removal of saved-result controls from the sidebar.
- Clear traffic demand ranges.
- Configurable maximum vehicle speed.
- Improved vehicle count terminology.
- Corrected SUMO replay configuration.
- Automatic activation of new simulation results.
- Reduced live optimization evaluation budget to 15 candidates.
- Live evaluation table during optimization.
- Consolidated optimization and performance results.
- Removal of the standalone Results page.
- Redesigned Knowledge Base interface.
- Removal of the explanation tolerance threshold.
- Consolidated Excel report export.

These refinements improve usability while preserving the integrated simulation, optimization, and reasoning modules.

## 17. Documentation

Additional technical documentation is available in the `docs/` directory.

- [Simulation Documentation](docs/Student1_Simulation.md)
- [Dashboard Documentation](docs/Student4_Dashboard.md)
- [System Integration Documentation](docs/Stadium_Integration.md)

Historical documentation may describe earlier system configurations and experimental settings.

## 18. Limitations

- Traffic demand and route capacities are modeling assumptions rather than measured field data.
- Recorded experiments use a single random seed.
- Hill Climbing does not guarantee a globally optimal solution.
- The live optimization search is limited to 15 candidate evaluations.
- Reducing the search budget may reduce search coverage.
- Actual vehicle speed remains subject to road speed limits and traffic conditions.
- Average delay excludes vehicle insertion delay, which is reported separately.
- Risk analysis provides preliminary capacity checks rather than additional SUMO simulations.
- Knowledge-based acceptance does not guarantee operational safety.
- Direct numerical improvement does not establish statistical significance.
- The dashboard network map is schematic; SUMO GUI provides actual modeled traffic visualization.
- Historical results may differ from new results because of changes in speed configuration and evaluation budget.

The system is an academic decision-support prototype and is not intended to replace professional traffic management or safety assessment.


## 19. Conclusion

The Event Traffic Management IDSS demonstrates how microscopic traffic simulation, simulation-based optimization, knowledge-based reasoning, and interactive visualization can support post-event traffic management.

The integrated system enables traffic managers to configure traffic conditions, evaluate alternative distributions, compare measurable performance indicators, understand intelligent recommendations, assess potential risks, and select suitable traffic management plans.

The project emphasizes transparency, explainability, computational efficiency, and human-centered decision support.

**The system recommends. The traffic manager decides.**



