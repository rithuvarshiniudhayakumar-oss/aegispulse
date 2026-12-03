"""Dependency-aware root-cause ranking (v2). A heuristic, not causal proof.

Three signals are combined for every anomalous service:
1. Impact  - how many other anomalous services depend on it (more = likelier cause)
2. Source  - penalty if it depends on another anomalous service (that one is likelier)
3. Timing  - it became anomalous earlier than the others (optional, needs `onsets`)
"""
import networkx as nx

# How strongly "went anomalous first" boosts a service. The earliest service
# gets a (1 + TIMING_WEIGHT)x boost; the latest gets none.
TIMING_WEIGHT = 2.0


def _minutes(value) -> float:
    """Accept a pandas Timestamp or a plain number; return minutes as float."""
    if hasattr(value, "timestamp"):
        return value.timestamp() / 60.0
    return float(value)


def anomaly_onsets(scored, flag: str = "alert") -> dict:
    """Find when each service started its CURRENT anomalous streak.

    `scored` is the DataFrame from AnomalyDetector.score(). Returns
    {service: timestamp}. Services not anomalous at the end are left out."""
    onsets = {}
    for svc, grp in scored.sort_values("timestamp").groupby("service"):
        flags = grp[flag].to_numpy()
        if len(flags) == 0 or not flags[-1]:
            continue
        i = len(flags) - 1
        while i > 0 and flags[i - 1]:
            i -= 1
        onsets[svc] = grp["timestamp"].iloc[i]
    return onsets


def _timing(names: set, onsets):
    """Return ({service: 0..1 timing score}, {service: minutes after the first}).

    Returns (None, None) when timing carries no information."""
    if not onsets:
        return None, None
    known = {s: _minutes(onsets[s]) for s in names if s in onsets}
    if len(known) < 2:
        return None, None
    earliest, latest = min(known.values()), max(known.values())
    span = latest - earliest
    if span <= 0:  # everyone started at the same time: timing says nothing
        return None, None
    score = {s: (1 - (known[s] - earliest) / span) if s in known else 0.0 for s in names}
    lag = {s: known[s] - earliest for s in known}
    return score, lag


def rank_root_causes(anomalous: dict, graph: nx.DiGraph, onsets: dict = None) -> list:
    """anomalous: service -> mean anomaly score. onsets: service -> when it went
    anomalous (optional). Returns candidates, best first.

    `share` is the candidate's fraction of total score, not a probability.
    `why` is a list of human-readable reasons for the ranking."""
    if not anomalous:
        return []
    names = set(anomalous)
    timing, lag = _timing(names, onsets)

    raw, why = {}, {}
    for svc, score in anomalous.items():
        dependents = nx.ancestors(graph, svc) & names
        dependencies = nx.descendants(graph, svc) & names

        value = max(score, 1.0) * (1 + len(dependents))
        value *= 0.5 ** len(dependencies)
        if timing is not None:
            value *= 1 + TIMING_WEIGHT * timing[svc]
        raw[svc] = value

        reasons = [f"{len(dependents)} anomalous service(s) depend on it"]
        if dependencies:
            reasons.append("it depends on anomalous " + ", ".join(sorted(dependencies)))
        if lag is not None and svc in lag:
            reasons.append("first to go anomalous" if lag[svc] == 0
                           else f"went anomalous {lag[svc]:.0f} min after the first")
        why[svc] = reasons

    total = sum(raw.values())
    ranked = sorted(raw.items(), key=lambda kv: kv[1], reverse=True)
    return [{"service": s, "score": round(v, 2), "share": round(v / total, 3), "why": why[s]}
            for s, v in ranked]
