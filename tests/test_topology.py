from fastapi.testclient import TestClient

from apps.api.main import app
from apps.dashboard.topology import build_topology_figure, layout_positions
from core.config import DEPENDENCIES, SERVICES

TOPOLOGY = {
    "nodes": SERVICES,
    "edges": [{"source": a, "target": b} for a, b in DEPENDENCIES],
}


def test_dependents_are_drawn_above_dependencies():
    pos = layout_positions(TOPOLOGY["nodes"], TOPOLOGY["edges"])
    assert pos["API Gateway"][1] > pos["Payment Service"][1] > pos["Database"][1]
    assert pos["User Service"][1] > pos["Database"][1]


def test_every_service_gets_a_position():
    pos = layout_positions(TOPOLOGY["nodes"], TOPOLOGY["edges"])
    assert set(pos) == set(SERVICES)


def test_map_builds_without_data():
    fig = build_topology_figure(TOPOLOGY)
    assert len(fig.layout.annotations) == len(DEPENDENCIES)  # one arrow per dependency
    assert "Root cause" not in [t.name for t in fig.data]


def test_root_cause_is_highlighted():
    services = [{"service": n, "anomaly_score": 80.0 if n == "Database" else 5.0,
                 "status": "ANOMALY" if n == "Database" else "HEALTHY",
                 "latency": 100.0, "error_rate": 1.0} for n in SERVICES]
    ranking = [{"service": "Database", "why": ["first to go anomalous"]}]
    fig = build_topology_figure(TOPOLOGY, services, ranking, "Database")
    ring = [t for t in fig.data if t.name == "Root cause"]
    pos = layout_positions(TOPOLOGY["nodes"], TOPOLOGY["edges"])
    assert len(ring) == 1
    assert ring[0].x[0] == pos["Database"][0]


def test_topology_endpoint_matches_config():
    response = TestClient(app).get("/topology")
    assert response.status_code == 200
    body = response.json()
    assert set(body["nodes"]) == set(SERVICES)
    assert len(body["edges"]) == len(DEPENDENCIES)