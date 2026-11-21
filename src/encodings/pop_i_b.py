"""
MÔ HÌNH POP-I-B: PARTIAL-ORDERING ILP ENCODING (HỆ BIẾN GREATER-THAN 1G)
Tuân thủ quy ước chuẩn của Faber, Jabrayilov, Mutzel (SAT 2024).

Mô hình toán học:
1. Biến quyết định:
   - G[v, i] in {0, 1} với v in V U {q}, i in {1, 2, ..., H-1}
     (Ý nghĩa: G[v, i] = 1 <=> c(v) > i, quy ước 1G)
     (q = n + 1 là đỉnh giả đại diện cho span cực đại)

2. Hàm mục tiêu:
   min (1 + sum_{i=1}^{H-1} G[q, i])

3. Các ràng buộc:
   - (1) Điều kiện biên hằng:
         G[v, k] = 1 nếu k < 1,
         G[v, k] = 0 nếu k >= H.
   - (2) Tính đơn điệu: G[v, i-1] - G[v, i] >= 0 với mọi v in V U {q}, i in {2, ..., H-1}
   - (3) Đỉnh giả q trội hơn: G[q, i] - G[v, i] >= 0 với mọi v in V, i in {1, ..., H-1}
   - (4) Ràng buộc khoảng cách cạnh (Faber et al. Eq. 17):
         (G[u, i-1] - G[u, i]) + (G[v, i-d] - G[v, i+d-1]) <= 1
         với mọi {u, v} in E, i in {1, ..., H} (cho cả 2 chiều (u, v) và (v, u)).
"""

import gurobipy as gp
from gurobipy import GRB

from src.utils.graph_parser import Graph


def build_pop_i_b_model(
    graph: Graph, upper_bound: int, lower_bound: int
) -> tuple[gp.Model, dict, int]:
    """
    Xây dựng mô hình ILP POP-I-B (Partial-Ordering ILP theo quy ước 1G) cho bài toán BCP.

    Đầu vào:
      - graph: đối tượng Graph (graph.num_vertices, graph.edges)
      - upper_bound: cận trên H
      - lower_bound: cận dưới LB

    Trả về:
      - tuple (model, G, q):
          model: đối tượng gp.Model đã setObjective
          G: dict ánh xạ (v, i) -> biến nhị phân G_{v, i} in {0, 1}
          q: chỉ số đỉnh giả (n + 1)
    """
    model = gp.Model("BCP_POP_I_B")

    n = graph.num_vertices
    q = n + 1
    H = upper_bound
    all_vertices = range(1, q + 1)

    # 1. Khởi tạo biến nhị phân G[v, i] <=> c(v) > i
    G = {}
    for v in all_vertices:
        for i in range(1, H):
            # Nếu là đỉnh giả q và i < lower_bound, chắc chắn c(q) >= LB > i => G[q, i] = 1 (lb=1.0)
            lb_val = 1.0 if (v == q and i < lower_bound) else 0.0
            G[v, i] = model.addVar(vtype=GRB.BINARY, lb=lb_val, ub=1.0, name=f"G_{v}_{i}")

    # Hàm truy xuất biến biên
    def get_G(v: int, k: int):
        if k < 1:
            return 1
        if k >= H:
            return 0
        return G[v, k]

    # 2. Hàm mục tiêu: min (1 + sum(G[q, i]))
    model.setObjective(
        1 + gp.quicksum(G[q, i] for i in range(1, H)),
        GRB.MINIMIZE,
    )

    # 3. Tính đơn điệu (Monotonicity): c(v) > i => c(v) > i-1 => G[v, i-1] >= G[v, i]
    for v in all_vertices:
        for i in range(2, H):
            model.addConstr(
                G[v, i - 1] - G[v, i] >= 0,
                name=f"mono_{v}_{i}",
            )

    # 4. Đỉnh giả q trội hơn: c(q) >= c(v) => G[q, i] >= G[v, i]
    for v in range(1, n + 1):
        for i in range(1, H):
            model.addConstr(
                G[q, i] - G[v, i] >= 0,
                name=f"dom_{v}_{i}",
            )

    # 5. Ràng buộc phân tách khoảng cách cạnh (Faber et al. Eq. 17)
    for u, v, d in graph.edges:
        for x, y in ((u, v), (v, u)):
            for i in range(1, H + 1):
                model.addConstr(
                    (get_G(x, i - 1) - get_G(x, i))
                    + (get_G(y, i - d) - get_G(y, i + d - 1))
                    <= 1,
                    name=f"sep_{x}_{y}_{i}",
                )

    return model, G, q
