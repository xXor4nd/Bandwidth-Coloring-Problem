"""
BỘ GIẢI QUY HOẠCH TUYẾN TÍNH NGUYÊN (MIP / ILP) BẰNG IBM ILOG CPLEX (docplex.mp)

Hỗ trợ 2 mô hình toán học:
1. ASS-I-B: Assignment ILP với biến nhị phân x_{v, i} in {0, 1} và biến span z >= 0.
2. POP-I-B: Partial-Ordering ILP với hệ biến bậc thang L_{v, i} in {0, 1} (1L).
"""

import time

try:
    import docplex.mp
    from docplex.mp.model import Model
    HAS_CPLEX_MIP = True
except ImportError:
    HAS_CPLEX_MIP = False

from src.solvers.sat_solver import SolverResult
from src.utils.bounds import compute_lb, compute_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def solve_bcp_cplex_mip(
    graph: Graph,
    model_type: str = "POP-I-B",
    time_limit_sec: float = 60.0,
    upper_bound: int | None = None,
    lower_bound: int | None = None,
    verbose: bool = False,
) -> SolverResult:
    """
    Giải bài toán BCP bằng IBM ILOG CPLEX MIP (docplex.mp).
    - Cấu hình đơn luồng (threads=1) và time_limit theo quy chuẩn khoa học.
    - Hỗ trợ model_type='ASS-I-B' hoặc 'POP-I-B'.
    """
    if not HAS_CPLEX_MIP:
        raise RuntimeError("docplex.mp hoặc cplex chưa được cài đặt trong môi trường Python.")

    lb = compute_lb(graph) if lower_bound is None else lower_bound
    H = compute_ub(graph) if upper_bound is None else upper_bound

    model_key = model_type.upper()
    n = graph.num_vertices
    start_time = time.perf_counter()

    mdl = Model(f"BCP_CPLEX_MIP_{model_key}")
    mdl.context.cplex_parameters.threads = 1
    mdl.context.cplex_parameters.timelimit = time_limit_sec

    if model_key == "ASS-I-B":
        # 1. Biến quyết định
        x = {
            (u, i): mdl.binary_var(name=f"x_{u}_{i}")
            for u in range(1, n + 1)
            for i in range(1, H + 1)
        }
        z = mdl.integer_var(lb=lb, ub=H, name="z")
        mdl.minimize(z)

        # 2. Ràng buộc ALO và chặn trên span z
        for u in range(1, n + 1):
            mdl.add_constraint(mdl.sum(x[u, i] for i in range(1, H + 1)) == 1, ctname=f"alo_{u}")
            mdl.add_constraint(z >= mdl.sum(i * x[u, i] for i in range(1, H + 1)), ctname=f"span_{u}")

        # 3. Ràng buộc phân tách khoảng cách
        for u, v, d in graph.edges:
            for i in range(1, H + 1):
                low = max(1, i - d + 1)
                high = min(H, i + d - 1)
                for j in range(low, high + 1):
                    mdl.add_constraint(x[u, i] + x[v, j] <= 1, ctname=f"sep_{u}_{v}_{i}_{j}")

    elif model_key == "POP-I-B":
        q = n + 1
        # Biến nhị phân G_{v, i} in {0, 1} (1G: c(v) > i) theo Faber et al. (SAT 2024)
        G = {}
        for v in range(1, q + 1):
            for i in range(1, H):
                G[v, i] = mdl.binary_var(name=f"G_{v}_{i}")
                if v == q and i < lb:
                    mdl.add_constraint(G[v, i] == 1, ctname=f"lb_q_{i}")

        def get_G(v: int, k: int):
            if k < 1:
                return 1
            if k >= H:
                return 0
            return G[v, k]

        # Hàm mục tiêu: min 1 + sum(G[q, i])
        mdl.minimize(1 + mdl.sum(G[q, i] for i in range(1, H)))

        # Tính đơn điệu: G[v, i-1] >= G[v, i]
        for v in range(1, q + 1):
            for i in range(2, H):
                mdl.add_constraint(G[v, i - 1] - G[v, i] >= 0, ctname=f"mono_{v}_{i}")

        # Đỉnh giả q trội hơn: G[q, i] >= G[v, i]
        for v in range(1, n + 1):
            for i in range(1, H):
                mdl.add_constraint(G[q, i] - G[v, i] >= 0, ctname=f"dom_{v}_{i}")

        # Phân tách khoảng cách cạnh (Faber et al. Eq. 17)
        for u, v, d in graph.edges:
            for x_node, y_node in ((u, v), (v, u)):
                for i in range(1, H + 1):
                    mdl.add_constraint(
                        (get_G(x_node, i - 1) - get_G(x_node, i))
                        + (get_G(y_node, i - d) - get_G(y_node, i + d - 1))
                        <= 1,
                        ctname=f"sep_{x_node}_{y_node}_{i}",
                    )
    else:
        raise ValueError(f"Không hỗ trợ mô hình '{model_type}'. Chọn 'ASS-I-B' hoặc 'POP-I-B'.")

    num_vars = mdl.number_of_variables
    num_constraints = mdl.number_of_constraints

    msol = mdl.solve(log_output=verbose)
    elapsed = time.perf_counter() - start_time

    best_solution: dict[int, int] = {}
    best_ub = H
    is_optimal = False

    if msol is not None:
        details = mdl.solve_details
        is_optimal = "optimal" in details.status.lower() if details is not None else True

        if model_key == "ASS-I-B":
            for u in range(1, n + 1):
                for i in range(1, H + 1):
                    if msol.get_value(x[u, i]) > 0.5:
                        best_solution[u] = i
                        break
        elif model_key == "POP-I-B":
            for u in range(1, n + 1):
                color = 1 + sum(1 for i in range(1, H) if msol.get_value(G[u, i]) > 0.5)
                best_solution[u] = color

        valid, msg = validate_coloring(graph, best_solution)
        if not valid:
            raise RuntimeError(f"CPLEX MIP sinh nghiệm vi phạm ràng buộc: {msg}")

        best_ub = compute_span(best_solution)

    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=num_vars,
        num_clauses_init=num_constraints,
    )
