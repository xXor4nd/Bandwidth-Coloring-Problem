"""
MODULE TÍNH CẬN DƯỚI (LB) VÀ CẬN TRÊN (UB / H) CHO BÀI TOÁN BCP

Bao gồm:
1. Cận dưới cơ sở: LB = max d(e) + 1.
2. Thuật toán tham lam Greedy Degree (Faber et al.):
   - Sắp xếp đỉnh tĩnh theo bậc giảm dần.
   - Tô màu tham lam giá trị nhỏ nhất khả thi.
   - Kiểm tra tính hợp lệ bằng validator.py.
3. Thuật toán DSatur BCP (Algorithm 1, Nguyen et al.):..
"""

from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def compute_lb(graph: Graph) -> int:
    if not graph.edges:
        return 1
    return max(d for _, _, d in graph.edges) + 1


def compute_simple_ub(graph: Graph) -> int:
    if not graph.edges:
        return 1
    max_d = max(d for _, _, d in graph.edges)
    return graph.num_vertices * max_d


def greedy_degree_bcp(graph: Graph) -> tuple[int, dict[int, int]]:
    """
    Thuật toán tô màu tham lam Greedy Degree (theo Faber et al.):
    - Bước 1: Tính bậc của từng đỉnh trong đồ thị (số đỉnh kề và tổng trọng số cạnh kề).
    - Bước 2: Sắp xếp các đỉnh theo thứ tự bậc giảm dần (Largest Degree First).
    - Bước 3: Lần lượt gán cho mỗi đỉnh màu nguyên dương c >= 1 nhỏ nhất sao cho:
              |c - c(v)| >= d(u, v) với mọi đỉnh kề v đã được tô màu.
    - Bước 4: Kiểm tra tính hợp lệ của nghiệm bằng validator.py.

    Trả về:
      tuple (span_H, coloring)
    """
    n = graph.num_vertices
    if n == 0:
        return 0, {}
    if not graph.edges:
        # Đồ thị rỗng không có cạnh: mọi đỉnh nhận màu 1
        return 1, {u: 1 for u in range(1, n + 1)}

    # 1. Tính bậc đỉnh (bậc cạnh và bậc trọng số)
    deg_count = {u: len(graph.adj.get(u, [])) for u in range(1, n + 1)}
    deg_weight = {u: sum(d for _, d in graph.adj.get(u, [])) for u in range(1, n + 1)}

    # Thử cả 2 chiến lược sắp xếp: bậc thông thường và bậc trọng số, lấy nghiệm tốt hơn
    order_unweighted = sorted(range(1, n + 1), key=lambda u: (deg_count[u], deg_weight[u], -u), reverse=True)
    order_weighted = sorted(range(1, n + 1), key=lambda u: (deg_weight[u], deg_count[u], -u), reverse=True)

    best_span = float("inf")
    best_coloring: dict[int, int] = {}

    for order in (order_unweighted, order_weighted):
        coloring: dict[int, int] = {}
        for u in order:
            c = 1
            while True:
                conflict = False
                for v, d in graph.adj.get(u, []):
                    if v in coloring:
                        if abs(c - coloring[v]) < d:
                            conflict = True
                            break
                if not conflict:
                    break
                c += 1
            coloring[u] = c

        span = compute_span(coloring)
        if span < best_span:
            best_span = span
            best_coloring = coloring

    # 4. Kiểm định tính hợp lệ tuyệt đối bằng validator.py
    is_valid, msg = validate_coloring(graph, best_coloring)
    if not is_valid:
        raise RuntimeError(f"Lỗi nội bộ: Greedy Degree sinh nghiệm không hợp lệ: {msg}")

    return int(best_span), best_coloring


def compute_greedy_ub(graph: Graph) -> int:
    """Trả về cận trên H thu được từ thuật toán Greedy Degree."""
    span, _ = greedy_degree_bcp(graph)
    return span


def compute_ub(graph: Graph) -> int:
    """
    Hàm chuẩn trả về cận trên H ban đầu cho các bộ giải exact (SAT, ILP, CP).
    Hiện tại sử dụng Greedy Degree (Faber et al.).
    """
    return compute_greedy_ub(graph)
