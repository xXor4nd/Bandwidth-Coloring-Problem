from src.utils.graph_parser import Graph


def validate_coloring(graph: Graph, coloring: dict[int, int]) -> tuple[bool, str]:
    for v in range(1, graph.num_vertices + 1):
        if v not in coloring:
            return False, f"Vertex {v} is unassigned"
        if coloring[v] < 1:
            return False, f"Vertex {v} has invalid color {coloring[v]}"

    for u, v, d in graph.edges:
        diff = abs(coloring[u] - coloring[v])
        if diff < d:
            return False, f"Separation violated on edge ({u}, {v}, d={d}): |{coloring[u]} - {coloring[v]}| = {diff} < {d}"

    return True, "Valid BCP coloring"


def compute_span(coloring: dict[int, int]) -> int:
    return max(coloring.values()) if coloring else 0
