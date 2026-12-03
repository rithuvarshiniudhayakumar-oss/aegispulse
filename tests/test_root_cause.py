import networkx as nx
import pandas as pd

from intelligence.root_cause import anomaly_onsets, rank_root_causes


def _graph():
    # Edge A -> B means "A depends on B"
    g = nx.DiGraph()
    g.add_edges_from([("Gateway", "Payment"), ("Payment", "DB"),
                      ("Gateway", "User"), ("User", "DB")])
    return g


def test_empty_input_returns_empty_list():
    assert rank_root_causes({}, _graph()) == []


def test_shared_dependency_ranks_first():
    anomalous = {"Gateway": 60, "Payment": 60, "User": 60, "DB": 60}
    assert rank_root_causes(anomalous, _graph())[0]["service"] == "DB"


def test_timing_breaks_a_tie():
    g = nx.DiGraph()
    g.add_nodes_from(["A", "B"])  # independent services
    anomalous = {"A": 60, "B": 60}
    result = rank_root_causes(anomalous, g, onsets={"A": 15, "B": 10})
    assert result[0]["service"] == "B"  # B went anomalous first


def test_identical_onsets_change_nothing():
    anomalous = {"Gateway": 60, "Payment": 60, "User": 60, "DB": 60}
    plain = rank_root_causes(anomalous, _graph())
    timed = rank_root_causes(anomalous, _graph(), onsets={s: 5 for s in anomalous})
    assert [r["service"] for r in plain] == [r["service"] for r in timed]


def test_every_result_explains_itself_and_shares_sum_to_one():
    result = rank_root_causes({"Payment": 70, "DB": 80}, _graph())
    assert all(r["why"] for r in result)
    assert abs(sum(r["share"] for r in result) - 1.0) < 0.01


def test_anomaly_onsets_finds_start_of_final_streak():
    ts = pd.date_range("2026-01-01", periods=6, freq="min")
    df = pd.DataFrame({
        "timestamp": list(ts) * 2,
        "service": ["A"] * 6 + ["B"] * 6,
        "alert": [False, True, False, False, True, True] + [False] * 6,
    })
    assert anomaly_onsets(df) == {"A": ts[4]}