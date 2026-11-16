"""
MÔ HÌNH POP-S-B: PARTIAL-ORDERING / ORDER SAT ENCODING (HỆ BIẾN BẬC THANG 1L)

Mô hình toán học:
1. Biến quyết định:
   L_{u, i} in {0, 1} với u in V, i in {1, ..., K-1} (L_{u, i} = 1 <=> c(u) <= i).
   Quy ước biên: L_{u, 0} = False, L_{u, K} = True.

2. Ràng buộc:
   - Tính đơn điệu (Monotonicity 2-CNF):
     L_{u, i} => L_{u, i+1}  ==>  (-L_{u, i} v L_{u, i+1})
   - Ràng buộc phân tách khoảng cách cạnh (Separation 4-CNF với xử lý tràn biên):
     (-L_{u, i} v L_{u, i-1} v L_{v, i-d} v -L_{v, i+d-1})
"""

from pysat.formula import CNF
from src.utils.graph_parser import Graph


def var_l(u: int, i: int, K: int) -> int:
    """Định danh biến bậc thang L_{u, i}."""
    return (u - 1) * (K - 1) + i


def encode_pop_s_b(graph: Graph, K: int) -> CNF:
    """Mã hóa mô hình POP-S-B (Order SAT) cho đồ thị và ngưỡng màu K."""
    cnf = CNF()

    if K <= 1:
        return cnf

    # 1. Monotonicity axioms (2-CNF): L_{u, i} => L_{u, i+1}
    for u in range(1, graph.num_vertices + 1):
        for i in range(1, K - 1):
            cnf.append([-var_l(u, i, K), var_l(u, i + 1, K)])

    # 2. Separation constraint (4-CNF với rút gọn biên)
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


encode_order = encode_pop_s_b


def decode_pop_s_b_model(model: list[int], num_vertices: int, K: int) -> dict[int, int]:
    """Trích xuất phép gán màu từ mô hình bậc thang POP-S-B (điểm chuyển từ 0 sang 1)."""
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


decode_order_model = decode_pop_s_b_model

