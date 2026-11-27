"""
BỘ GIẢI QUY HOẠCH TUYẾN TÍNH NGUYÊN (MIP / ILP) BẰNG GUROBI OPTIMIZER (gurobipy)

Hỗ trợ 2 mô hình toán học:
1. ASS-I-B: Assignment ILP (src/encodings/ass_i_b.py)
2. POP-I-B: Partial-Ordering ILP (src/encodings/pop_i_b.py)
"""

import os
import time

# Tự động phát hiện và thiết lập đường dẫn license Gurobi nếu chưa có trong môi trường
if "GRB_LICENSE_FILE" not in os.environ:
    user_lic = os.path.expanduser("~/gurobi.lic")
    for candidate_lic in [
        user_lic,
        os.path.join(user_lic, "gurobi.lic"),
        r"C:\gurobi\gurobi.lic",
    ]:
        if os.path.isfile(candidate_lic):
            os.environ["GRB_LICENSE_FILE"] = candidate_lic
            break

try:
    import gurobipy as gp
    from gurobipy import GRB
    HAS_GUROBI = True
except ImportError:
    HAS_GUROBI = False

from src.encodings.ass_i_b import build_ass_i_b_model
from src.encodings.pop_i_b import build_pop_i_b_model
from src.solvers.sat_solver import SolverResult
from src.utils.bounds import compute_lb, compute_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def solve_bcp_gurobi_mip(
    graph: Graph,
    model_type: str = "ASS-I-B",
    time_limit_sec: float = 60.0,
    upper_bound: int | None = None,
    lower_bound: int | None = None,
    verbose: bool = False,
) -> SolverResult:
    """Solve BCP with Gurobi MIP (single-threaded) using ASS-I-B or POP-I-B."""
    if not HAS_GUROBI:
        raise RuntimeError("gurobipy is not installed.")

    lb = compute_lb(graph) if lower_bound is None else lower_bound
    H = compute_ub(graph) if upper_bound is None else upper_bound

    model_key = model_type.upper()
    start_time = time.perf_counter()

    if model_key == "ASS-I-B":
        model, var_dict, _ = build_ass_i_b_model(graph, H, lb)
    elif model_key == "POP-I-B":
        model, var_dict, _ = build_pop_i_b_model(graph, H, lb)
    else:
        raise ValueError(f"Unsupported model '{model_type}'. Choose 'ASS-I-B' or 'POP-I-B'.")

    model.setParam("Threads", 1)
    model.setParam("TimeLimit", time_limit_sec)
    if not verbose:
        model.setParam("OutputFlag", 0)

    model.optimize()
    elapsed = time.perf_counter() - start_time

    num_vars = model.NumVars
    num_constraints = model.NumConstrs

    best_solution: dict[int, int] = {}
    best_ub = H
    is_optimal = model.Status == GRB.OPTIMAL

    if model.SolCount > 0:
        if model_key == "ASS-I-B":
            for v in range(1, graph.num_vertices + 1):
                for i in range(1, H + 1):
                    if var_dict[v, i].X > 0.5:
                        best_solution[v] = i
                        break
        elif model_key == "POP-I-B":
            for v in range(1, graph.num_vertices + 1):
                best_solution[v] = 1 + sum(1 for i in range(1, H) if var_dict[v, i].X > 0.5)

        valid, msg = validate_coloring(graph, best_solution)
        if not valid:
            raise RuntimeError(f"Gurobi produced an invalid coloring: {msg}")

        best_ub = compute_span(best_solution)

    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=num_vars,
        num_clauses_init=num_constraints,
    )

