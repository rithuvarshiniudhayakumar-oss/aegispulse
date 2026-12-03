# 🛡️ AegisPulse

**Incident intelligence for microservices.** AegisPulse simulates telemetry, detects anomalies, scores risk, ranks likely root causes using the service dependency graph and failure timing, and tracks incidents through a validated lifecycle.

![Tests](https://github.com/rithuvarshiniudhayakumar-oss/aegispulse/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-blue)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED)

![AegisPulse topology map: a Database Overload with the root cause ringed in red](docs/assets/topology-database.png)

*Topology view during a Database Overload. Colour is the anomaly score, and the red ring marks the likely root cause.*

**[Live demo](https://aegispulse-u3bvhu4shhyhvzejutt9fq.streamlit.app/)** (free tier: the first load can take up to a minute while the API wakes up)

*Topology view during a Database Overload. Colour is the anomaly score, and the red ring marks the likely root cause.*

## What it does

- **Simulates** 5 microservices with healthy baselines and 5 failure scenarios. Faults cascade through dependencies with a per-hop delay, and every row carries a ground-truth label.
- **Detects** anomalies with one Isolation Forest per service, trained on healthy data. Scores are absolute (0-100), not relative to other services.
- **Ranks root causes** by combining the dependency graph with *when* each service went anomalous, and explains each ranking in plain language.
- **Tracks incidents** (OPEN → ACKNOWLEDGED → RESOLVED), deduplicated by root cause, with validated transitions.
- **Observes itself** through Prometheus metrics at `/metrics`.

## Architecture

```mermaid
flowchart LR
    SIM[Simulator<br/>5 services, cascading faults] --> DET[Isolation Forest<br/>one model per service]
    DET --> RISK[Risk scoring]
    DET --> RCA[Root-cause ranking<br/>graph + timing]
    RISK --> ENG[Incident engine]
    RCA --> ENG
    ENG <--> DB[(SQLite)]
    ENG --> API[FastAPI<br/>/metrics]
    API --> UI[Streamlit dashboard]
    API --> PROM[Prometheus]
```

Service dependencies (an arrow means "depends on"):

```mermaid
flowchart TD
    GW[API Gateway] --> PAY[Payment Service]
    GW --> USR[User Service]
    PAY --> DBS[(Database)]
    USR --> DBS
    PAY --> NOT[Notification Service]
```

## How root-cause ranking works

For every anomalous service, the score combines three signals:

1. **Impact:** how many other anomalous services depend on it (more means a likelier cause).
2. **Source:** a penalty if it depends on another anomalous service, because that one is the likelier source.
3. **Timing:** a boost if it went anomalous earlier than the others.

Each ranked service comes back with a `why` list, for example "first to go anomalous" or "went anomalous 2 min after the first", so the result can be audited instead of trusted blindly.

## Run with Docker

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Dashboard | http://localhost:8501 |
| API docs | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn apps.api.main:app --reload
streamlit run apps/dashboard/app.py
pytest -q
```

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/scenarios` | Available failure scenarios |
| GET | `/topology` | Service dependency graph |
| POST | `/simulate` | Run a monitoring cycle |
| GET | `/incidents` | List incidents |
| GET | `/incidents/{id}` | One incident |
| PATCH | `/incidents/{id}/status` | Acknowledge or resolve |
| GET | `/benchmark` | Evaluate detector and root cause |
| GET | `/metrics` | Prometheus metrics |

## Benchmark

<!-- BENCHMARK:START -->
Measured over 10 seeds per scenario (18000 samples).

| Metric | Value |
|---|---|
| Precision | 0.954 |
| Recall | 0.855 |
| F1 | 0.902 |
| False positive rate | 0.0058 |
| False alarms on normal operations | 0.0 |

| Scenario | Root-cause top-1 accuracy |
|---|---|
| Database Overload | 1.0 |
| Payment Service Failure | 1.0 |
| API Gateway Degradation | 1.0 |
| Notification Failure | 1.0 |
| User Service Failure | 1.0 |
<!-- BENCHMARK:END -->

### Ablation: does the timing signal help?

Run with `python scripts/run_ablation.py` (full table in [`docs/ablation.md`](docs/ablation.md)).

Root-cause accuracy is **1.0 with and without timing** on every current scenario. The simulator is not yet hard enough to separate the two versions, so the timing signal's benefit is unproven. What it does add today is an explanation for every ranking. Harder scenarios (simultaneous failures, noisy false alarms) are the next step.

## Limitations

- Training and test data come from the same simulator, so these numbers are optimistic compared with real infrastructure.
- Root-cause ranking is a heuristic, not causal proof.
- Recommendations are simulated and never executed.

## Roadmap

- [x] Per-service anomaly detection with absolute scores
- [x] Dependency-graph and timing-aware root-cause ranking with explanations
- [x] Incident lifecycle with deduplication
- [x] Topology map in the dashboard
- [ ] Harder scenarios (simultaneous failures, noisy false alarms)
- [ ] Ingest real metrics through an endpoint
- [ ] AI-generated incident summaries and postmortem drafts
- [ ] Slack and webhook alerts

## Tech stack

Python · FastAPI · Streamlit · scikit-learn · NetworkX · Plotly · SQLite · Prometheus · Docker · GitHub Actions · pytest

## License

MIT