from pysat.formula import CNF
from src.utils.graph_parser import Graph


def var_l(u: int, i: int, K: int) -> int:
    return (u - 1) * (K - 1) + i


def encode_order(graph: Graph, K: int) -> CNF:
    cnf = CNF()

    if K <= 1:
        return cnf

    # Monotonicity axioms (2-CNF): L_{u, i} => L_{u, i+1}  ==>  (-L_{u, i} v L_{u, i+1})
    for u in range(1, graph.num_vertices + 1):
        for i in range(1, K - 1):
            cnf.append([-var_l(u, i, K), var_l(u, i + 1, K)])

    # Separation constraint (4-CNF with boundary reduction):
    # For edge {u, v} and color i in 1..K:
    # c(u) = i => (c(v) <= i - d or c(v) >= i + d)
    # (-L_{u, i} v L_{u, i-1} v L_{v, i-d} v -L_{v, i+d-1})
    for u, v, d in graph.edges:
        for src, dst in ((u, v), (v, u)):
            for i in range(1, K + 1):
                clause: list[int] = []
                is_tautology = False

                # Literal 1: -L_{src, i}
                if i < K:
                    clause.append(-var_l(src, i, K))

                # Literal 2: L_{src, i-1}
                if i > 1:
                    clause.append(var_l(src, i - 1, K))

                # Literal 3: L_{dst, i-d}
                if i - d >= K:
                    is_tautology = True
                elif i - d > 0:
                    clause.append(var_l(dst, i - d, K))

                # Literal 4: -L_{dst, i+d-1}
                if i + d - 1 <= 0:
                    is_tautology = True
                elif i + d - 1 < K:
                    clause.append(-var_l(dst, i + d - 1, K))

                if not is_tautology and clause:
                    cnf.append(clause)

    return cnf


def decode_order_model(model: list[int], num_vertices: int, K: int) -> dict[int, int]:
    if K <= 1:
        return {u: 1 for u in range(1, num_vertices + 1)}

    true_vars = set(lit for lit in model if lit > 0)
    coloring: dict[int, int] = {}

    for u in range(1, num_vertices + 1):
        color = K
        for i in range(1, K):
            if var_l(u, i, K) in true_vars:
                color = i
                break
        coloring[u] = color

    return coloring
