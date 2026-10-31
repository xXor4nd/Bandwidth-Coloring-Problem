from pysat.formula import CNF
from src.utils.graph_parser import Graph


def var_id(u: int, color: int, K: int) -> int:
    return (u - 1) * K + color


def encode_pairwise(graph: Graph, K: int) -> CNF:
    cnf = CNF()

    # At-Least-One (ALO): each vertex must receive at least one color
    for u in range(1, graph.num_vertices + 1):
        cnf.append([var_id(u, i, K) for i in range(1, K + 1)])

    # At-Most-One (AMO - Pairwise): a vertex cannot receive two distinct colors
    for u in range(1, graph.num_vertices + 1):
        for i in range(1, K):
            for j in range(i + 1, K + 1):
                cnf.append([-var_id(u, i, K), -var_id(u, j, K)])

    # Separation constraint: |c(u) - c(v)| >= d for each edge (u, v, d)
    for u, v, d in graph.edges:
        for i in range(1, K + 1):
            low = max(1, i - d + 1)
            high = min(K, i + d - 1)
            for j in range(low, high + 1):
                cnf.append([-var_id(u, i, K), -var_id(v, j, K)])

    return cnf


def decode_pairwise_model(model: list[int], num_vertices: int, K: int) -> dict[int, int]:
    coloring: dict[int, int] = {}
    max_var = num_vertices * K

    for lit in model:
        if 0 < lit <= max_var:
            u = (lit - 1) // K + 1
            color = (lit - 1) % K + 1
            coloring[u] = color

    return coloring
