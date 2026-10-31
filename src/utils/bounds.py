from src.utils.graph_parser import Graph


def compute_lb(graph: Graph) -> int:
    if not graph.edges:
        return 1
    return max(d for _, _, d in graph.edges) + 1


def compute_simple_ub(graph: Graph) -> int:
    if not graph.edges:
        return 1
    max_d = max(d for _, _, d in graph.edges)
    return graph.num_vertices * max_d
