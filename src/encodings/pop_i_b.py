"""
MÔ HÌNH POP-I-B: PARTIAL-ORDERING ILP ENCODING (HỆ BIẾN BẬC THANG 1L)

Mô hình toán học:
1. Biến quyết định:
   - L[v, i] in {0, 1} với v in V U {q}, i in {0, 1, ..., H} (L[v, i] = 1 <=> c(v) <= i)
     (q = n + 1 là đỉnh giả đại diện cho span cực đại)

2. Hàm mục tiêu:
   min (H - sum_{i=1}^{H-1} L[q, i])

3. Các ràng buộc:
   - (1) Điều kiện biên: L[v, 0] == 0, L[v, H] == 1 với mọi v in V U {q}
   - (2) Tính đơn điệu: L[v, i+1] - L[v, i] >= 0 với mọi v in V U {q}, i in {0, ..., H-1}
   - (3) Đỉnh giả q trội hơn: L[v, i] - L[q, i] >= 0 với mọi v in V, i in {1, ..., H-1}
   - (4) Khoảng cách cạnh 4 biến:
         (L[u, i] - L[u, i-1]) + (L[v, i+d-1] - L[v, i-d]) <= 1
         với mọi e = {u, v} in E, i in {1, ..., H} (cho cả 2 chiều (u, v) và (v, u)).
         Hằng số biên: L[v, k] = 0 nếu k <= 0, L[v, k] = 1 nếu k >= H.
"""

import gurobipy as gp
from gurobipy import GRB

from src.utils.graph_parser import Graph


def build_pop_i_b_model(
    graph: Graph, upper_bound: int, lower_bound: int
) -> tuple[gp.Model, dict, int]:
    """
    Xây dựng mô hình ILP POP-I-B (Partial-Ordering ILP) cho bài toán BCP.

    Đầu vào:
      - graph: đối tượng Graph (graph.num_vertices, graph.edges)
      - upper_bound: cận trên H
      - lower_bound: cận dưới LB

    Trả về:
      - tuple (model, L, q):
          model: đối tượng gp.Model đã setObjective
          L: dict ánh xạ (v, i) -> biến nhị phân bậc thang
          q: chỉ số đỉnh giả (thường chọn n + 1)
    """
    model = gp.Model("BCP_POP_I_B")

    n = graph.num_vertices
    q = n + 1
    H = upper_bound
    all_vertices = range(1, q + 1)

    L = {}
    for v in all_vertices:
        for i in range(1, H):
            ub = 0.0 if (v == q and i < lower_bound) else 1.0
            L[v, i] = model.addVar(vtype=GRB.BINARY, ub=ub, name=f"L_{v}_{i}")

    def get_L(v: int, k: int):
        if k <= 0:
            return 0
        if k >= H:
            return 1
        return L[v, k]

    model.setObjective(
        H - gp.quicksum(L[q, i] for i in range(1, H)),
        GRB.MINIMIZE,
    )

    for v in all_vertices:
        for i in range(1, H - 1):
            model.addConstr(
                L[v, i + 1] - L[v, i] >= 0,
                name=f"mono_{v}_{i}",
            )

    for v in range(1, n + 1):
        for i in range(1, H):
            model.addConstr(
                L[v, i] - L[q, i] >= 0,
                name=f"dom_{v}_{i}",
            )

    for u, v, d in graph.edges:
        for x, y in ((u, v), (v, u)):
            for i in range(1, H + 1):
                model.addConstr(
                    (get_L(x, i) - get_L(x, i - 1))
                    + (get_L(y, i + d - 1) - get_L(y, i - d))
                    <= 1,
                    name=f"sep_{x}_{y}_{i}",
                )

    return model, L, q
