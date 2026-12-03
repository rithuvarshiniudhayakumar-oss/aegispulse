"""Service topology map for the dashboard.

Services are drawn in layers: a service that others depend on sits below them.
Colour shows the anomaly score, and the likely root cause gets a red ring."""
import plotly.graph_objects as go

COLORSCALE = [[0.0, "#2ecc71"], [0.5, "#f1c40f"], [1.0, "#e74c3c"]]


def layout_positions(nodes, edges, spacing=1.6):
    """Return {service: (x, y)}. Top layer = services nothing depends on."""
    callers = {n: [] for n in nodes}  # services that depend on n
    for e in edges:
        callers[e["target"]].append(e["source"])

    depth = {}

    def get_depth(n):
        if n not in depth:
            depth[n] = 0 if not callers[n] else 1 + max(get_depth(c) for c in callers[n])
        return depth[n]

    layers = {}
    for n in nodes:
        layers.setdefault(get_depth(n), []).append(n)

    pos = {}
    for d in sorted(layers):
        members = layers[d]
        # Order each layer under its callers so arrows cross as little as possible.
        members.sort(key=lambda n: (
            sum(pos[c][0] for c in callers[n]) / len(callers[n]) if callers[n] else 0.0, n))
        k = len(members)
        for i, n in enumerate(members):
            pos[n] = ((i - (k - 1) / 2) * spacing, -float(d))
    return pos


def _hover(name, record, reasons, is_root):
    lines = [f"<b>{name}</b>"]
    if is_root:
        lines.append("<b>Likely root cause</b>")
    if record:
        lines += [
            f"Status: {record.get('status', '?')}",
            f"Anomaly score: {record.get('anomaly_score')}",
            f"Latency: {record.get('latency')} ms",
            f"Error rate: {record.get('error_rate')}%",
        ]
    lines += [f"- {r}" for r in reasons]
    return "<br>".join(lines)


def build_topology_figure(topology, services=None, ranking=None, root_cause=None):
    """topology: the /topology response. services, ranking, root_cause come from
    a /simulate result. With no data the map is drawn in neutral grey."""
    nodes, edges = topology["nodes"], topology["edges"]
    pos = layout_positions(nodes, edges)
    by_service = {r["service"]: r for r in (services or [])}
    reasons = {r["service"]: r.get("why", []) for r in (ranking or [])}

    fig = go.Figure()

    # Arrows point from a service to the services it depends on.
    arrows = []
    for e in edges:
        (x0, y0), (x1, y1) = pos[e["source"]], pos[e["target"]]
        arrows.append(dict(
            x=x0 + 0.72 * (x1 - x0), y=y0 + 0.72 * (y1 - y0),
            ax=x0 + 0.3 * (x1 - x0), ay=y0 + 0.3 * (y1 - y0),
            xref="x", yref="y", axref="x", ayref="y", text="",
            showarrow=True, arrowhead=3, arrowsize=1.2, arrowwidth=1.5,
            arrowcolor="#8a8f98"))
    fig.update_layout(annotations=arrows)

    marker = dict(size=44, line=dict(width=2, color="#2b2f36"))
    if by_service:
        marker.update(
            color=[by_service.get(n, {}).get("anomaly_score") or 0 for n in nodes],
            colorscale=COLORSCALE, cmin=0, cmax=100,
            colorbar=dict(title="Anomaly score", thickness=12))
    else:
        marker.update(color="#9aa0a6")

    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes],
        mode="markers",
        marker=marker, showlegend=False, name="Services",
        hovertext=[_hover(n, by_service.get(n), reasons.get(n, []), n == root_cause)
                   for n in nodes],
        hoverinfo="text"))

    if root_cause in pos:
        fig.add_trace(go.Scatter(
            x=[pos[root_cause][0]], y=[pos[root_cause][1]], mode="markers",
            marker=dict(size=66, symbol="circle-open", color="#e74c3c", line=dict(width=4)),
            name="Root cause", hoverinfo="skip"))
    # Labels sit in their own trace, below the ring, so the ring never covers them.
    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in nodes], y=[pos[n][1] - 0.3 for n in nodes],
        mode="text", text=nodes, textposition="middle center",
        showlegend=False, hoverinfo="skip", name="Labels"))
        
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    fig.update_layout(
        height=520, margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(visible=False, range=[min(xs) - 1.4, max(xs) + 1.4]),
        yaxis=dict(visible=False, range=[min(ys) - 0.7, max(ys) + 0.6]),
        legend=dict(orientation="h", y=1.04),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    return fig