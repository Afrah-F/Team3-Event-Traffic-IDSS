# Student 4 - Dashboard, Evaluation and Report Coordination

## Run
```
python -m pip install -r optimization/requirements.txt
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```
Live simulation and optimization additionally need SUMO (`sumo --version`, SUMO_HOME and PATH set).
Saved-result pages work without SUMO.

## Structure
- `dashboard/app.py` - UI (Dashboard, Simulation, Optimization, Knowledge Base, Results, Reports)
- `dashboard/services.py` - loading, validation, live runs, replay, exports
- `tests/test_dashboard.py` - loader, scenario consistency, selection, error handling

## Data sources
`results/stadium_optimization_<scenario>/` (comparison, optimization_results, knowledge_results, alternatives.csv).
Saved results are labelled "recorded, not live". Missing or inconsistent files show an error; there is no silent fallback.

## Test evidence (fill in with your own run and screenshots)
- Unit tests: `python -m unittest tests.test_dashboard -v` -> 13 tests.
- Live low-demand run (SUMO 1.28.0, seed 42): baseline delay 24.22 s, 25 real evaluations,
  optimized delay 23.87 s (matches the saved pilot).
- TODO: screenshots of each page; live medium/high run on your machine.

## Limitations
- Modeled traffic, one seed, limited search budget; Hill Climbing gives no global-optimality guarantee.
- Risk analysis = preliminary capacity checks, not new SUMO simulations.
- Acceptance by the knowledge rules is not a safety guarantee; the traffic manager decides.
- The network map is a schematic. Use the SUMO GUI replay for the real network.