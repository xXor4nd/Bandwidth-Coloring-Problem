"""
1. Cross-paradigm comparison (SAT POP-S-B, POPH-S-B, baseline ASS-S-B, Gurobi MIP, CPLEX MIP, CPLEX CP, OR-Tools CP-SAT).
2. SAT Ablation study (Incremental vs Non-incremental, Order vs Hybrid, 5 AMO encodings: Pairwise, Binary, SeqCounter, Product, Commander).
3. Immediate append-to-CSV per run with resume support.
4. Independent validation of every solution via validator.py.
"""

import argparse
import csv
import multiprocessing
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# Thêm thư mục gốc dự án vào sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Tự động nạp môi trường ảo myvenv nếu có
venv_site = PROJECT_ROOT / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

from src.solvers.cplex_cp_solver import HAS_DOCPLEX_CP, solve_bcp_cplex_cp
from src.solvers.cplex_mip_solver import HAS_CPLEX_MIP, solve_bcp_cplex_mip
from src.solvers.gurobi_mip_solver import HAS_GUROBI, solve_bcp_gurobi_mip
from src.solvers.incremental_sat_solver import (
    solve_bcp_incremental_hybrid_sat,
    solve_bcp_incremental_order_sat,
    solve_bcp_incremental_pairwise_sat,
)
from src.solvers.ortools_cpsat_solver import HAS_ORTOOLS_CPSAT, solve_bcp_ortools_cpsat
from src.solvers.sat_solver import (
    solve_bcp_hybrid_sat,
    solve_bcp_order_sat,
    solve_bcp_pairwise_sat,
)
from src.utils.bounds import compute_lb, compute_ub
from src.utils.graph_parser import Graph, parse_dimacs_col
from src.utils.validator import validate_coloring

CSV_HEADERS = [
    "timestamp",
    "instance",
    "solver",
    "mode",
    "num_vertices",
    "num_edges",
    "LB",
    "initial_UB",
    "best_ub",
    "is_optimal",
    "is_valid",
    "num_vars",
    "num_clauses_or_constraints",
    "runtime_sec",
    "error_msg",
]


def append_csv_row(csv_path: str, row_dict: dict):
    """Ghi ngay một dòng kết quả vào CSV và flush đĩa ngay lập tức."""
    file_exists = os.path.isfile(csv_path)
    os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
    with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row_dict)


def load_completed_keys(csv_path: str) -> set[tuple[str, str, str]]:
    """Tải tập các bộ (instance, solver, mode) đã hoàn thành để hỗ trợ cờ --resume."""
    if not os.path.isfile(csv_path):
        return set()
    completed = set()
    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            completed.add((row["instance"], row["solver"], row["mode"]))
    return completed


def run_single_sat_order(graph: Graph, ub: int, lb: int, mode: str, timeout: float) -> dict:
    start_time = time.perf_counter()
    try:
        if mode == "Incremental_Assump":
            res = solve_bcp_incremental_order_sat(graph, use_assumptions=True, initial_ub=ub, lb=lb, time_limit_sec=timeout)
        elif mode == "Incremental_Clause":
            res = solve_bcp_incremental_order_sat(graph, use_assumptions=False, initial_ub=ub, lb=lb, time_limit_sec=timeout)
        else:
            res = solve_bcp_order_sat(graph, initial_ub=ub, lb=lb, time_limit_sec=timeout)

        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


def run_single_sat_hybrid(graph: Graph, ub: int, lb: int, mode: str, timeout: float) -> dict:
    start_time = time.perf_counter()
    try:
        if mode == "Incremental":
            res = solve_bcp_incremental_hybrid_sat(graph, initial_ub=ub, lb=lb, time_limit_sec=timeout)
        else:
            res = solve_bcp_hybrid_sat(graph, initial_ub=ub, lb=lb, time_limit_sec=timeout)

        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


def run_single_sat_direct(graph: Graph, ub: int, lb: int, amo_type: str, incremental: bool, timeout: float) -> dict:
    start_time = time.perf_counter()
    try:
        if incremental:
            res = solve_bcp_incremental_pairwise_sat(graph, initial_ub=ub, lb=lb, time_limit_sec=timeout)
        else:
            res = solve_bcp_pairwise_sat(graph, amo_type=amo_type, initial_ub=ub, lb=lb, time_limit_sec=timeout)

        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


def run_single_gurobi(graph: Graph, ub: int, lb: int, model_type: str, timeout: float) -> dict:
    if not HAS_GUROBI:
        return {"error_msg": "gurobipy chưa được cài đặt", "runtime_sec": 0.0, "best_ub": ub, "is_optimal": False, "is_valid": False, "num_vars": 0, "num_clauses_or_constraints": 0}

    start_time = time.perf_counter()
    try:
        res = solve_bcp_gurobi_mip(graph, model_type=model_type, upper_bound=ub, lower_bound=lb, time_limit_sec=timeout)
        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


def run_single_cplex_mip(graph: Graph, ub: int, lb: int, model_type: str, timeout: float) -> dict:
    if not HAS_CPLEX_MIP:
        return {"error_msg": "docplex.mp chưa được cài đặt", "runtime_sec": 0.0, "best_ub": ub, "is_optimal": False, "is_valid": False, "num_vars": 0, "num_clauses_or_constraints": 0}

    start_time = time.perf_counter()
    try:
        res = solve_bcp_cplex_mip(graph, model_type=model_type, upper_bound=ub, lower_bound=lb, time_limit_sec=timeout)
        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


def run_single_cplex_cp(graph: Graph, ub: int, lb: int, timeout: float) -> dict:
    if not HAS_DOCPLEX_CP:
        return {"error_msg": "docplex.cp chưa được cài đặt", "runtime_sec": 0.0, "best_ub": ub, "is_optimal": False, "is_valid": False, "num_vars": 0, "num_clauses_or_constraints": 0}

    start_time = time.perf_counter()
    try:
        res = solve_bcp_cplex_cp(graph, upper_bound=ub, lower_bound=lb, time_limit_sec=timeout)
        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


def run_single_cpsat(graph: Graph, ub: int, lb: int, timeout: float) -> dict:
    if not HAS_ORTOOLS_CPSAT:
        return {"error_msg": "ortools chưa được cài đặt", "runtime_sec": 0.0, "best_ub": ub, "is_optimal": False, "is_valid": False, "num_vars": 0, "num_clauses_or_constraints": 0}

    start_time = time.perf_counter()
    try:
        res = solve_bcp_ortools_cpsat(graph, upper_bound=ub, lower_bound=lb, time_limit_sec=timeout)
        is_valid = False
        if res.best_solution:
            valid, _ = validate_coloring(graph, res.best_solution)
            is_valid = valid

        return {
            "best_ub": res.best_ub,
            "is_optimal": res.is_optimal,
            "is_valid": is_valid,
            "num_vars": res.num_vars_init,
            "num_clauses_or_constraints": res.num_clauses_init,
            "runtime_sec": round(res.runtime_sec, 3),
            "error_msg": "",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(min(elapsed, timeout), 3),
            "error_msg": str(e),
        }


CONFIGS = {
    # 1. SAT POP-S-B (Order Encoding)
    "pop_s_b_inc": ("POP-S-B", "Incremental_Assump", lambda g, ub, lb, to: run_single_sat_order(g, ub, lb, "Incremental_Assump", to)),
    "pop_s_b_clause": ("POP-S-B", "Incremental_Clause", lambda g, ub, lb, to: run_single_sat_order(g, ub, lb, "Incremental_Clause", to)),
    "pop_s_b_noninc": ("POP-S-B", "Non_Incremental", lambda g, ub, lb, to: run_single_sat_order(g, ub, lb, "Non_Incremental", to)),

    # 2. SAT POPH-S-B (Hybrid Encoding)
    "poph_s_b_inc": ("POPH-S-B", "Incremental", lambda g, ub, lb, to: run_single_sat_hybrid(g, ub, lb, "Incremental", to)),
    "poph_s_b_noninc": ("POPH-S-B", "Non_Incremental", lambda g, ub, lb, to: run_single_sat_hybrid(g, ub, lb, "Non_Incremental", to)),

    # 3. SAT ASS-S-B (Direct / Assignment Baseline & AMO variants)
    "ass_s_b_inc": ("ASS-S-B", "Incremental_Pairwise", lambda g, ub, lb, to: run_single_sat_direct(g, ub, lb, "pairwise", True, to)),
    "ass_s_b_noninc": ("ASS-S-B", "Non_Incremental_Pairwise", lambda g, ub, lb, to: run_single_sat_direct(g, ub, lb, "pairwise", False, to)),
    "ass_s_b_binary": ("ASS-S-B", "AMO_Binary", lambda g, ub, lb, to: run_single_sat_direct(g, ub, lb, "binary", False, to)),
    "ass_s_b_seqcounter": ("ASS-S-B", "AMO_SeqCounter", lambda g, ub, lb, to: run_single_sat_direct(g, ub, lb, "seqcounter", False, to)),
    "ass_s_b_product": ("ASS-S-B", "AMO_Product", lambda g, ub, lb, to: run_single_sat_direct(g, ub, lb, "product", False, to)),
    "ass_s_b_commander": ("ASS-S-B", "AMO_Commander", lambda g, ub, lb, to: run_single_sat_direct(g, ub, lb, "commander", False, to)),

    # 4. MIP Gurobi (Threads = 1)
    "pop_i_b_gurobi": ("POP-I-B", "Gurobi_MIP", lambda g, ub, lb, to: run_single_gurobi(g, ub, lb, "POP-I-B", to)),
    "ass_i_b_gurobi": ("ASS-I-B", "Gurobi_MIP", lambda g, ub, lb, to: run_single_gurobi(g, ub, lb, "ASS-I-B", to)),

    # 5. MIP CPLEX (threads = 1)
    "pop_i_b_cplex": ("POP-I-B", "CPLEX_MIP", lambda g, ub, lb, to: run_single_cplex_mip(g, ub, lb, "POP-I-B", to)),
    "ass_i_b_cplex": ("ASS-I-B", "CPLEX_MIP", lambda g, ub, lb, to: run_single_cplex_mip(g, ub, lb, "ASS-I-B", to)),

    # 6. CPLEX CP (threads = 1)
    "cplex_cp": ("CP-Model", "CPLEX_CP", lambda g, ub, lb, to: run_single_cplex_cp(g, ub, lb, to)),

    # 7. Google OR-Tools CP-SAT (workers = 1)
    "ortools_cpsat": ("CP-SAT", "Google_ORTools", lambda g, ub, lb, to: run_single_cpsat(g, ub, lb, to)),
}

SUITES = {
    # So sánh toàn diện giữa các trường phái (kèm baseline ASS-S-B)
    "cross": [
        "pop_s_b_inc",
        "poph_s_b_inc",
        "ass_s_b_inc",
        "pop_i_b_gurobi",
        "ass_i_b_gurobi",
        "pop_i_b_cplex",
        "cplex_cp",
        "ortools_cpsat",
    ],
    # Nghiên cứu chuyên sâu mã hóa SAT (Ablation Study)
    "ablation-sat": [
        "pop_s_b_inc",
        "pop_s_b_clause",
        "pop_s_b_noninc",
        "poph_s_b_inc",
        "poph_s_b_noninc",
        "ass_s_b_inc",
        "ass_s_b_noninc",
        "ass_s_b_binary",
        "ass_s_b_seqcounter",
        "ass_s_b_product",
        "ass_s_b_commander",
    ],
    # Chạy thử nhanh kiểm tra hệ thống
    "fast": [
        "pop_s_b_inc",
        "ortools_cpsat",
    ],
}


def _worker_solver(conn, runner_key: str, graph: Graph, ub: int, lb: int, timeout: float):
    try:
        _, _, runner_fn = CONFIGS[runner_key]
        res = runner_fn(graph, ub, lb, timeout)
        conn.send(("OK", res))
    except Exception as e:
        conn.send(("ERR", str(e)))
    finally:
        conn.close()


def run_solver_safely(runner_key: str, graph: Graph, ub: int, lb: int, timeout: float) -> dict:
    parent_conn, child_conn = multiprocessing.Pipe(duplex=False)
    p = multiprocessing.Process(
        target=_worker_solver,
        args=(child_conn, runner_key, graph, ub, lb, timeout),
    )
    start_t = time.perf_counter()
    p.start()
    child_conn.close()

    p.join(timeout=timeout)
    elapsed = time.perf_counter() - start_t

    if p.is_alive():
        p.terminate()
        p.join(timeout=3.0)
        if p.is_alive():
            try:
                p.kill()
            except Exception:
                pass
        return {
            "best_ub": ub,
            "is_optimal": False,
            "is_valid": False,
            "num_vars": 0,
            "num_clauses_or_constraints": 0,
            "runtime_sec": round(timeout, 3),
            "error_msg": f"Process Timeout (> {timeout}s)",
        }

    has_data = False
    try:
        has_data = parent_conn.poll()
    except (BrokenPipeError, EOFError, OSError):
        has_data = False

    if has_data:
        try:
            status, res = parent_conn.recv()
            try:
                parent_conn.close()
            except Exception:
                pass
            if status == "OK":
                return res
            return {
                "best_ub": ub,
                "is_optimal": False,
                "is_valid": False,
                "num_vars": 0,
                "num_clauses_or_constraints": 0,
                "runtime_sec": round(min(elapsed, timeout), 3),
                "error_msg": res,
            }
        except (EOFError, BrokenPipeError, OSError):
            pass

    try:
        parent_conn.close()
    except Exception:
        pass

    return {
        "best_ub": ub,
        "is_optimal": False,
        "is_valid": False,
        "num_vars": 0,
        "num_clauses_or_constraints": 0,
        "runtime_sec": round(min(elapsed, timeout), 3),
        "error_msg": "Process terminated unexpectedly or memory limit exceeded",
    }


def natural_sort_key(file_path: Path) -> tuple[int, str]:
    """Sắp xếp tự nhiên các file GEOM theo thứ tự kích thước: GEOM20, GEOM20a, ..., GEOM120b."""
    stem = file_path.stem
    num_match = re.search(r"\d+", stem)
    num = int(num_match.group()) if num_match else 0
    alpha = re.sub(r"^\w+\d+", "", stem)
    return num, alpha


def run_benchmark(args):
    # Xác định danh sách solvers
    if args.solvers:
        active_keys = [k for k in args.solvers if k in CONFIGS]
    else:
        active_keys = SUITES.get(args.suite, SUITES["cross"])

    # Tập hợp danh sách file đồ thị
    data_dir = Path(args.data_dir)
    pattern = getattr(args, "pattern", "*.col") or "*.col"
    all_files = sorted(data_dir.glob(pattern), key=natural_sort_key)
    if args.suite == "ablation-sat" and not args.instances:
        all_files = [f for f in all_files if f.stem.upper().startswith("GEOM")]
    if args.instances:
        wanted = {inst.removesuffix(".col").lower() for inst in args.instances}
        all_files = [f for f in all_files if f.stem.lower() in wanted]

    if not all_files:
        print(f"Không tìm thấy đồ thị nào phù hợp trong thư mục '{data_dir}'.")
        return

    csv_path = args.output
    completed_runs = load_completed_keys(csv_path) if args.resume else set()

    print("=" * 80)
    print("BCP BENCHMARK RUNNER (BANDWIDTH COLORING PROBLEM)")
    print(f"Số lượng đồ thị : {len(all_files)} file ({all_files[0].stem} -> {all_files[-1].stem})")
    print(f"Danh sách Solver : {active_keys}")
    print(f"Giới hạn Timeout : {args.timeout}s / đồ thị")
    print(f"File kết quả CSV : {csv_path}")
    print(f"Chế độ Resume    : {args.resume} (đã xong từ trước: {len(completed_runs)} lượt)")
    print("=" * 80)

    total_runs = 0
    solver_solved_count = {k: 0 for k in active_keys}

    for g_idx, fpath in enumerate(all_files, 1):
        inst_name = fpath.stem
        graph = parse_dimacs_col(str(fpath))
        lb = compute_lb(graph)
        ub = compute_ub(graph)

        print(f"\n[{g_idx}/{len(all_files)}] {inst_name} (|V|={graph.num_vertices}, |E|={len(graph.edges)}, LB={lb}, Greedy_H={ub})")

        for key in active_keys:
            solver_name, mode_name, runner_fn = CONFIGS[key]

            # Kiểm tra resume
            if (inst_name, solver_name, mode_name) in completed_runs:
                print(f"  {key:<22} -> [SKIPPED ] Đã có trong CSV")
                continue

            # Thực thi solver an toàn với hard process timeout
            res = run_solver_safely(key, graph, ub, lb, args.timeout)

            # Đánh giá trạng thái
            if res["is_optimal"]:
                status_str = "OPTIMAL"
                solver_solved_count[key] += 1
            elif res["best_ub"] < ub:
                status_str = "FEASIBLE"
            elif res["runtime_sec"] >= args.timeout:
                status_str = "TIMEOUT"
            elif res["error_msg"]:
                status_str = "ERROR"
            else:
                status_str = "UNKNOWN"

            v_str = "VALID" if res["is_valid"] else "NO_SOL"

            print(
                f"  {key:<22} -> [{status_str:<8}|{v_str:<6}] "
                f"UB: {res['best_ub']:<4} "
                f"Vars: {res['num_vars']:<6} "
                f"Cons: {res['num_clauses_or_constraints']:<7} "
                f"Time: {res['runtime_sec']:>7.2f}s"
            )

            # Ghi dòng dữ liệu vào CSV
            row = {
                "timestamp": datetime.now().isoformat(),
                "instance": inst_name,
                "solver": solver_name,
                "mode": mode_name,
                "num_vertices": graph.num_vertices,
                "num_edges": len(graph.edges),
                "LB": lb,
                "initial_UB": ub,
                "best_ub": res["best_ub"],
                "is_optimal": res["is_optimal"],
                "is_valid": res["is_valid"],
                "num_vars": res["num_vars"],
                "num_clauses_or_constraints": res["num_clauses_or_constraints"],
                "runtime_sec": res["runtime_sec"],
                "error_msg": res["error_msg"],
            }
            append_csv_row(csv_path, row)
            completed_runs.add((inst_name, solver_name, mode_name))
            total_runs += 1

    print("\n" + "=" * 80)
    print(f"BENCHMARK HOÀN TẤT. Tổng số lượt chạy mới: {total_runs}")
    print(f"Kết quả lưu tại: {csv_path}")
    print("Thống kê số đồ thị giải tối ưu (#Optimal):")
    for k in active_keys:
        s_name, m_name, _ = CONFIGS[k]
        print(f"  {k:<22} ({s_name} - {m_name}): {solver_solved_count[k]}/{len(all_files)} tối ưu")
    print("=" * 80)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BCP Automated Benchmark Runner")
    parser.add_argument("--suite", choices=list(SUITES.keys()), default="cross", help="Tập thực nghiệm: cross, ablation-sat, fast")
    parser.add_argument("--solvers", nargs="+", help="Chỉ định danh sách solver cụ thể cần chạy")
    parser.add_argument("--instances", nargs="+", help="Chỉ định danh sách đồ thị cụ thể (vd: GEOM20 GEOM30)")
    parser.add_argument("--timeout", type=float, default=300.0, help="Thời gian giới hạn cho mỗi đồ thị (giây)")
    parser.add_argument("--data-dir", type=str, default="data", help="Thư mục chứa các file .col")
    parser.add_argument("--pattern", type=str, default="*.col", help="Mẫu tên file (vd: GEOM*.col)")
    parser.add_argument("--output", type=str, default="results/benchmark_geom.csv", help="Đường dẫn file CSV đầu ra")
    parser.add_argument("--resume", action="store_true", help="Bỏ qua các instance đã hoàn thành trong CSV")

    args = parser.parse_args()
    run_benchmark(args)
