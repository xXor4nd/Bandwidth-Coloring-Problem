"""
MÔ HÌNH POPH-S-B: HYBRID ORDER SAT ENCODING (HỆ 2 BIẾN x VÀ L)

Mô hình toán học:
1. Biến quyết định:
   - x_{u, i} in {0, 1} với u in V, i in {1, ..., K} (biến gán trực tiếp).
   - L_{u, i} in {0, 1} với u in V, i in {1, ..., K-1} (biến bậc thang).

2. Ràng buộc:
   - Tính đơn điệu trên L (2-CNF): (-L_{u, i} v L_{u, i+1}).
   - Channeling clauses (Nối biến x và L):
     x_{u, i} <=> (L_{u, i} and not L_{u, i-1}).
   - Separation constraint (3-CNF):
     (-x_{src, i} v L_{dst, i-d} v -L_{dst, i+d-1}).
"""

from pysat.formula import CNF
from src.utils.graph_parser import Graph


def var_x(u: int, color: int, K: int) -> int:
    """Định danh biến trực tiếp x_{u, color}."""
    return (u - 1) * K + color


def var_l(u: int, i: int, num_vertices: int, K: int) -> int:
    """Định danh biến bậc thang L_{u, i} trong mô hình lai."""
    return num_vertices * K + (u - 1) * (K - 1) + i


def encode_poph_s_b(graph: Graph, K: int) -> CNF:
    """Mã hóa mô hình POPH-S-B (Hybrid SAT) cho đồ thị và ngưỡng màu K."""
    cnf = CNF()
    n = graph.num_vertices

    if K <= 1:
        for u in range(1, n + 1):
            cnf.append([var_x(u, 1, K)])
        return cnf

    # 1. Monotonicity on L variables (2-CNF)
    for u in range(1, n + 1):
        for i in range(1, K - 1):
            cnf.append([-var_l(u, i, n, K), var_l(u, i + 1, n, K)])

    # 2. Channeling clauses: x_{u, i} <=> (L_{u, i} and not L_{u, i-1})
    for u in range(1, n + 1):
        for i in range(1, K + 1):
            x_lit = var_x(u, i, K)

            # (-x_{u, i} v L_{u, i})
            if i < K:
                cnf.append([-x_lit, var_l(u, i, n, K)])

            # (-x_{u, i} v -L_{u, i-1})
            if i > 1:
                cnf.append([-x_lit, -var_l(u, i - 1, n, K)])

            # (x_{u, i} v -L_{u, i} v L_{u, i-1})
            if i == 1:
                cnf.append([x_lit, -var_l(u, 1, n, K)])
            elif i == K:
                cnf.append([x_lit, var_l(u, K - 1, n, K)])
            else:
                cnf.append([x_lit, -var_l(u, i, n, K), var_l(u, i - 1, n, K)])

    # 3. Separation constraint (3-CNF với rút gọn biên)
    for u, v, d in graph.edges:
        for src, dst in ((u, v), (v, u)):
            for i in range(1, K + 1):
                clause = [-var_x(src, i, K)]
                is_tautology = False

                # L_{dst, i-d}
                if i - d >= K:
                    is_tautology = True
                elif i - d > 0:
                    clause.append(var_l(dst, i - d, n, K))

                # -L_{dst, i+d-1}
                if i + d - 1 <= 0:
                    is_tautology = True
                elif i + d - 1 < K:
                    clause.append(-var_l(dst, i + d - 1, n, K))

                if not is_tautology:
                    cnf.append(clause)

    return cnf


encode_hybrid = encode_poph_s_b


def decode_poph_s_b_model(model: list[int], num_vertices: int, K: int) -> dict[int, int]:
    """Trích xuất phép gán màu từ mô hình lai POPH-S-B."""
    coloring: dict[int, int] = {}
    max_x_var = num_vertices * K

    for lit in model:
        if 0 < lit <= max_x_var:
            u = (lit - 1) // K + 1
            color = (lit - 1) % K + 1
            coloring[u] = color

    # Fallback giải mã qua biến bậc thang L nếu biến x chưa gán
    if len(coloring) < num_vertices and K > 1:
        true_vars = set(lit for lit in model if lit > max_x_var)
        for u in range(1, num_vertices + 1):
            if u not in coloring:
                color = K
                for i in range(1, K):
                    if var_l(u, i, num_vertices, K) in true_vars:
                        color = i
                        break
                coloring[u] = color

    return coloring


decode_hybrid_model = decode_poph_s_b_model

