import os
import time

# ------------------------------------------------------------------------------
# Cấu hình tự động đường dẫn CPLEX CP Optimizer (bản quyền)
# ------------------------------------------------------------------------------
candidate_cp_exes = [
    r"E:\cpoptimizer\bin\x64_win64\cpoptimizer.exe",
    r"C:\Program Files\IBM\ILOG\CPLEX_Studio2211\cpoptimizer\bin\x64_win64\cpoptimizer.exe",
    r"C:\Program Files\IBM\ILOG\CPLEX_Studio2210\cpoptimizer\bin\x64_win64\cpoptimizer.exe",
]
candidate_cplex_bins = [
    r"E:\cplex\bin\x64_win64",
    r"C:\Program Files\IBM\ILOG\CPLEX_Studio2211\cplex\bin\x64_win64",
    r"C:\Program Files\IBM\ILOG\CPLEX_Studio2210\cplex\bin\x64_win64",
]

for bin_dir in candidate_cplex_bins:
    if os.path.isdir(bin_dir) and bin_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")

try:
    from docplex.cp.config import context
    from docplex.cp.model import CpoModel

    for cp_exe in candidate_cp_exes:
        if os.path.isfile(cp_exe):
            context.solver.local.execfile = cp_exe
            cp_dir = os.path.dirname(cp_exe)
            if cp_dir not in os.environ.get("PATH", ""):
                os.environ["PATH"] = cp_dir + os.pathsep + os.environ.get("PATH", "")
            break
    HAS_DOCPLEX_CP = True
except ImportError:
    HAS_DOCPLEX_CP = False

from src.solvers.sat_solver import SolverResult
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def solve_bcp_cplex_cp(
    graph: Graph,
    time_limit_sec: float = 60.0,
    upper_bound: int | None = None,
    lower_bound: int | None = None,
    verbose: bool = False,
) -> SolverResult:
    """
    Giải BCP bằng IBM ILOG CPLEX CP Optimizer (Natural Integer Formulation).
    Hỗ trợ trực tiếp hàm trị tuyệt đối phi tuyến: |c_u - c_v| >= d.
    """
    if not HAS_DOCPLEX_CP:
        raise RuntimeError("docplex.cp chưa được cài đặt hoặc không tìm thấy binary cpoptimizer.")

    n = graph.num_vertices
    lb = compute_lb(graph) if lower_bound is None else lower_bound
    H = compute_simple_ub(graph) if upper_bound is None else upper_bound

    start_time = time.perf_counter()
    mdl = CpoModel(name="BCP_CPLEX_CP")

    # 1. Biến quyết định nguyên tự nhiên: c[v] in [1, H]
    c = {v: mdl.integer_var(min=1, max=H, name=f"c_{v}") for v in range(1, n + 1)}

    # 2. Biến mục tiêu span z_max = max(c[v])
    z_max = mdl.max([c[v] for v in range(1, n + 1)])
    mdl.add(mdl.minimize(z_max))

    # 3. Ràng buộc phân tách khoảng cách cạnh phi tuyến
    for u, v, d in graph.edges:
        mdl.add(mdl.abs(c[u] - c[v]) >= d)

    # 4. Cấu hình giải: đơn luồng (Workers=1) để so sánh công bằng
    params = {
        "TimeLimit": time_limit_sec,
        "Workers": 1,
        "LogVerbosity": "Normal" if verbose else "Quiet",
    }

    msol = mdl.solve(**params)
    elapsed = time.perf_counter() - start_time

    best_solution: dict[int, int] = {}
    best_ub = H
    is_optimal = False

    if msol and msol.is_solution():
        is_optimal = msol.get_solve_status() == "Optimal"
        for v in range(1, n + 1):
            best_solution[v] = int(msol.get_value(c[v]))

        valid, msg = validate_coloring(graph, best_solution)
        if not valid:
            raise RuntimeError(f"Nghiệm CPLEX CP vi phạm ràng buộc: {msg}")

        best_ub = compute_span(best_solution)

    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=n,
        num_clauses_init=len(graph.edges),
    )

