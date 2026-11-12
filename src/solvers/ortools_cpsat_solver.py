import time

try:
    from ortools.sat.python import cp_model

    HAS_ORTOOLS_CPSAT = True
except ImportError:
    HAS_ORTOOLS_CPSAT = False

from src.solvers.sat_solver import SolverResult
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def solve_bcp_ortools_cpsat(
    graph: Graph,
    time_limit_sec: float = 60.0,
    upper_bound: int | None = None,
    lower_bound: int | None = None,
    verbose: bool = False,
) -> SolverResult:
    """
    Giải BCP bằng Google OR-Tools CP-SAT (Boolean Reification).
    Mỗi cạnh {u, v} dùng biến boolean b:
      b = True  => c_u - c_v >= d
      b = False => c_v - c_u >= d
    """
    if not HAS_ORTOOLS_CPSAT:
        raise RuntimeError("ortools chưa được cài đặt trong môi trường này.")

    n = graph.num_vertices
    lb = compute_lb(graph) if lower_bound is None else lower_bound
    H = compute_simple_ub(graph) if upper_bound is None else upper_bound

    start_time = time.perf_counter()
    model = cp_model.CpModel()

    # 1. Biến nguyên màu: c[v] in [1, H]
    c = {v: model.NewIntVar(1, H, f"c_{v}") for v in range(1, n + 1)}

    # 2. Biến span mục tiêu z_max = max(c[v])
    z_max = model.NewIntVar(lb, H, "z_max")
    model.AddMaxEquality(z_max, [c[v] for v in range(1, n + 1)])
    model.Minimize(z_max)

    # 3. Ràng buộc phân tách khoảng cách dùng Boolean Reification
    for u, v, d in graph.edges:
        b = model.NewBoolVar(f"b_{u}_{v}")
        model.Add(c[u] - c[v] >= d).OnlyEnforceIf(b)
        model.Add(c[v] - c[u] >= d).OnlyEnforceIf(b.Not())

    # 4. Cấu hình solver: đơn luồng (num_search_workers = 1) và time limit
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_sec
    solver.parameters.num_search_workers = 1
    solver.parameters.log_search_progress = verbose

    status = solver.Solve(model)
    elapsed = time.perf_counter() - start_time

    best_solution: dict[int, int] = {}
    best_ub = H
    is_optimal = status == cp_model.OPTIMAL

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for v in range(1, n + 1):
            best_solution[v] = int(solver.Value(c[v]))

        valid, msg = validate_coloring(graph, best_solution)
        if not valid:
            raise RuntimeError(f"Nghiệm OR-Tools CP-SAT vi phạm ràng buộc: {msg}")

        best_ub = compute_span(best_solution)

    total_vars = n + len(graph.edges) + 1
    total_constrs = 2 * len(graph.edges) + 1

    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=total_vars,
        num_clauses_init=total_constrs,
    )

