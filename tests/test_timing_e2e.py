from incident.engine import IncidentEngine
from intelligence.root_cause import anomaly_onsets
from simulator.telemetry import generate_timeseries
from storage.database import Database


def test_database_is_first_to_go_anomalous(detector):
    scored = detector.score(generate_timeseries("Database Overload", seed=1))
    onsets = anomaly_onsets(scored)
    assert "Database" in onsets
    assert all(onsets["Database"] <= t for t in onsets.values())


def test_ranking_explains_itself(detector, tmp_path):
    engine = IncidentEngine(Database(str(tmp_path / "t.db")), detector)
    result = engine.analyze("Database Overload", seed=1)
    top = result["root_cause_ranking"][0]
    assert top["service"] == "Database"
    assert top["why"]  # a non-empty list of reasons