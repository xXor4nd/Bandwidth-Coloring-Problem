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
from src.utils.bounds import compute_lb, compute_simple_ub, compute_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


def check_gurobi_license() -> tuple[bool, str]:
    """Kiểm tra gurobipy và trạng thái license."""
    if not HAS_GUROBI:
        return False, "Thư viện 'gurobipy' chưa được cài đặt trong môi trường Python."

    lic_file = os.environ.get("GRB_LICENSE_FILE", "")
    try:
        m = gp.Model("license_test")
        m.setParam("OutputFlag", 0)
        x = m.addVar(vtype=GRB.BINARY, name="x")
        m.setObjective(x, GRB.MINIMIZE)
        m.optimize()
        m.dispose()
        return True, f"Gurobi sẵn sàng hoạt động (License: {lic_file or 'Mặc định hệ thống'})."
    except gp.GurobiError as e:
        return False, f"Lỗi bản quyền Gurobi: {e}"


def solve_bcp_gurobi_mip(
    graph: Graph,
    model_type: str = "ASS-I-B",
    time_limit_sec: float = 60.0,
    upper_bound: int | None = None,
    lower_bound: int | None = None,
    verbose: bool = False,
) -> SolverResult:
    """
    Bộ giải MIP/ILP cho bài toán BCP sử dụng Gurobi Optimizer.
    Gọi trực tiếp mô hình từ src/encodings/ass_i_b.py hoặc src/encodings/pop_i_b.py.
    Cấu hình đơn luồng Threads=1 và TimeLimit theo chuẩn CONTEXT.md.
    """
    if not HAS_GUROBI:
        raise RuntimeError("gurobipy chưa được cài đặt hoặc không tìm thấy.")

    lb = compute_lb(graph) if lower_bound is None else lower_bound
    H = compute_ub(graph) if upper_bound is None else upper_bound

    model_key = model_type.upper()
    start_time = time.perf_counter()

    # Ủy quyền xây dựng mô hình cho các file tương ứng trong src/encodings/
    if model_key == "ASS-I-B":
        model, var_dict, _ = build_ass_i_b_model(graph, H, lb)
    elif model_key == "POP-I-B":
        model, var_dict, q_idx = build_pop_i_b_model(graph, H, lb)
    else:
        raise ValueError(f"Mô hình không hỗ trợ: '{model_type}'. Chọn 'ASS-I-B' hoặc 'POP-I-B'.")

    # Cấu hình chuẩn hóa theo quy chuẩn nghiên cứu (Threads=1, TimeLimit)
    model.setParam("Threads", 1)
    model.setParam("TimeLimit", time_limit_sec)
    if not verbose:
        model.setParam("OutputFlag", 0)

    # Chạy tối ưu hóa
    model.optimize()
    elapsed = time.perf_counter() - start_time

    num_vars = model.NumVars
    num_constraints = model.NumConstrs

    # Trích xuất và kiểm tra tính hợp lệ của lời giải
    best_solution: dict[int, int] = {}
    best_ub = H
    is_optimal = model.Status == GRB.OPTIMAL

    if model.SolCount > 0:
        if model_key == "ASS-I-B":
            # Trích xuất màu từ biến nhị phân x[v, i]
            for v in range(1, graph.num_vertices + 1):
                for i in range(1, H + 1):
                    if var_dict[v, i].X > 0.5:
                        best_solution[v] = i
                        break
        elif model_key == "POP-I-B":
            # Trích xuất màu từ biến bậc thang L[v, i] (điểm chuyển từ 0 sang 1)
            for v in range(1, graph.num_vertices + 1):
                color = H
                for i in range(1, H):
                    if var_dict[v, i].X > 0.5:
                        color = i
                        break
                best_solution[v] = color

        valid, msg = validate_coloring(graph, best_solution)
        if not valid:
            raise RuntimeError(f"Gurobi sinh nghiệm vi phạm ràng buộc: {msg}")

        best_ub = compute_span(best_solution)

    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=num_vars,
        num_clauses_init=num_constraints,
    )


# Alias tương thích ngược
solve_bcp_ilp = solve_bcp_gurobi_mip

