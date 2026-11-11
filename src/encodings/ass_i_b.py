"""
MÔ HÌNH ASS-I-B: ASSIGNMENT ILP ENCODING (MÃ HÓA GÁN TRỰC TIẾP)

Mô hình toán học:
1. Biến quyết định:
   - x[v, i] in {0, 1} với v in V, i in {1, ..., H} (x[v, i] = 1 <=> c(v) = i)
   - z_max in [LB, H] (biến đại diện cho span cực đại)

2. Hàm mục tiêu:
   min z_max

3. Các ràng buộc:
   - (1) Gán duy nhất 1 màu: sum_{i=1}^{H} x[v, i] == 1 với mọi v in V
   - (2) Khoảng cách cạnh: x[u, i] + x[v, j] <= 1 với mọi {u, v} in E và |i - j| < d(u, v)
   - (3) Ràng buộc span: z_max >= sum_{i=1}^{H} i * x[v, i] với mọi v in V
"""

import gurobipy as gp
from gurobipy import GRB

from src.utils.graph_parser import Graph


def build_ass_i_b_model(graph: Graph, upper_bound: int, lower_bound: int) -> tuple[gp.Model, dict, gp.Var]:
    """
    Xây dựng mô hình ILP ASS-I-B (Assignment ILP) cho bài toán BCP.

    Đầu vào:
      - graph: đối tượng Graph (graph.num_vertices, graph.edges)
      - upper_bound: cận trên H
      - lower_bound: cận dưới LB

    Trả về:
      - tuple (model, x, z_max):
          model: đối tượng gp.Model đã setObjective
          x: dict ánh xạ (v, i) -> biến nhị phân
          z_max: biến span mục tiêu
    """
    model = gp.Model("BCP_ASS_I_B")

    n = graph.num_vertices
    H = upper_bound

    # 1. Khởi tạo biến nhị phân x[v, i]
    x = {}
    for v in range(1, n + 1):
        for i in range(1, H + 1):
            x[v, i] = model.addVar(vtype=GRB.BINARY, name=f"x_{v}_{i}")

    # 2. Khởi tạo biến z_max đại diện cho span cực đại
    z_max = model.addVar(
        lb=lower_bound,
        ub=upper_bound,
        vtype=GRB.CONTINUOUS,
        name="z_max",
    )

    # 3. Hàm mục tiêu: Cực tiểu hóa span z_max
    model.setObjective(z_max, GRB.MINIMIZE)

    # 4. Ràng buộc (1): Mỗi đỉnh v được gán đúng 1 màu
    for v in range(1, n + 1):
        model.addConstr(
            gp.quicksum(x[v, i] for i in range(1, H + 1)) == 1,
            name=f"assign_{v}",
        )

    # 5. Ràng buộc (2): Phân tách khoảng cách cạnh |c(u) - c(v)| >= d
    for u, v, d in graph.edges:
        for i in range(1, H + 1):
            low = max(1, i - d + 1)
            high = min(H, i + d - 1)
            for j in range(low, high + 1):
                model.addConstr(
                    x[u, i] + x[v, j] <= 1,
                    name=f"sep_{u}_{v}_{i}_{j}",
                )

    # 6. Ràng buộc (3): z_max chặn trên màu của tất cả các đỉnh
    for v in range(1, n + 1):
        model.addConstr(
            z_max >= gp.quicksum(i * x[v, i] for i in range(1, H + 1)),
            name=f"span_{v}",
        )

    return model, x, z_max
