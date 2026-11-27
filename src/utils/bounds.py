"""
Lower bound (LB) and greedy Largest-Degree-First upper bound (H) for BCP.
"""

from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def compute_lb(graph: Graph) -> int:
    if not graph.edges:
        return 1
    return max(d for _, _, d in graph.edges) + 1


def compute_simple_ub(graph: Graph) -> int:
    if not graph.edges:
        return 1
    max_d = max(d for _, _, d in graph.edges)
    return graph.num_vertices * max_d


def greedy_degree_bcp(graph: Graph) -> tuple[int, dict[int, int]]:
    """Largest-Degree-First (LDF) greedy heuristic (Faber et al., SAT 2024)."""
    n = graph.num_vertices
    if n == 0:
        return 0, {}
    if not graph.edges:
        return 1, {u: 1 for u in range(1, n + 1)}

    deg_count = {u: len(graph.adj.get(u, [])) for u in range(1, n + 1)}
    deg_weight = {u: sum(d for _, d in graph.adj.get(u, [])) for u in range(1, n + 1)}

    order_unweighted = sorted(range(1, n + 1), key=lambda u: (deg_count[u], deg_weight[u], -u), reverse=True)
    order_weighted = sorted(range(1, n + 1), key=lambda u: (deg_weight[u], deg_count[u], -u), reverse=True)

    best_span = float("inf")
    best_coloring: dict[int, int] = {}

    for order in (order_unweighted, order_weighted):
        coloring: dict[int, int] = {}
        for u in order:
            c = 1
            while any(v in coloring and abs(c - coloring[v]) < d for v, d in graph.adj.get(u, [])):
                c += 1
            coloring[u] = c

        span = compute_span(coloring)
        if span < best_span:
            best_span = span
            best_coloring = coloring

    is_valid, msg = validate_coloring(graph, best_coloring)
    if not is_valid:
        raise RuntimeError(f"Greedy LDF produced an invalid coloring: {msg}")

    return int(best_span), best_coloring


def compute_greedy_ub(graph: Graph) -> int:
    span, _ = greedy_degree_bcp(graph)
    return span


def compute_ub(graph: Graph) -> int:
    return compute_greedy_ub(graph)
