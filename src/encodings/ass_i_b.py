"""
MÔ HÌNH ASS-I-B: ASSIGNMENT ILP ENCODING (MÃ HÓA GÁN TRỰC TIẾP)

Mô hình toán học:
1. Biến quyết định:
   - x[v, i] in {0, 1} với v in V, i in {1, ..., H} (x[v, i] = 1 <=> c(v) = i)
   - z_max >= 0 (biến đại diện cho span cực đại)

2. Hàm mục tiêu:
   min z_max

3. Các ràng buộc:
   - (1) Gán duy nhất 1 màu: sum_{i=1}^{H} x[v, i] == 1 với mọi v in V
   - (2) Khoảng cách cạnh: x[u, i] + x[v, j] <= 1 với mọi {u, v} in E và |i - j| < d(u, v)
   - (3) Ràng buộc span: z_max >= sum_{i=1}^{H} i * x[v, i] với mọi v in V
"""

from src.utils.graph_parser import Graph


def build_ass_i_b_model(graph: Graph, upper_bound: int, lower_bound: int):
    """
    TODO: khởi tạo biến, hàm mục tiêu và ràng buộc tại đây.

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
    raise NotImplementedError("chưa hoàn thiện code mô hình ASS-I-B trong file ass_i_b.py.")

