"""
src/applications/frequency_assignment.py

Frequency Assignment Problem (FAP) in Cellular Mobile Networks.
Applied to the MS-CAP (Minimum Span Cellular Assignment Problem) benchmark suite
(Dias et al. 2021, Nguyen Kim Trung Duc).

Key Constraints:
- Electromagnetic Interference Separation: |f(u) - f(v)| >= d(u, v) for interfering cells.
- Co-channel interference (d = 1) and adjacent-channel interference (d >= 2).
- Spectrum Span Minimization: Minimize K = max f(u).
"""

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.solvers.incremental_sat_solver import solve_bcp_incremental_order_sat
from src.solvers.ortools_cpsat_solver import HAS_ORTOOLS_CPSAT, solve_bcp_ortools_cpsat
from src.utils.bounds import compute_lb, compute_ub, greedy_degree_bcp
from src.utils.graph_parser import Graph, parse_dimacs_col
from src.utils.validator import validate_coloring


@dataclass
class FAPResult:
    network_name: str
    num_cells: int
    num_interference_pairs: int
    spectrum_span: int
    lower_bound: int
    greedy_span: int
    channel_assignment: dict[int, int]
    is_optimal: bool
    is_interference_free: bool
    runtime_sec: float
    spectrum_saving_percent: float


def load_fap_network(file_path: str | Path) -> tuple[str, Graph]:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file mạng viễn thông: {file_path}")
    graph = parse_dimacs_col(str(path))
    return path.stem, graph


def solve_fap(
    graph: Graph,
    network_name: str = "Unknown_Network",
    solver: str = "pop_s_b",
    timeout: float = 60.0,
) -> FAPResult:
    """
    Giải bài toán phân bổ tần số vô tuyến cho mạng di động tế bào.
    Sử dụng mô hình SAT Order Encoding (POP-S-B) hoặc Google OR-Tools CP-SAT.
    """
    lb = compute_lb(graph)
    greedy_span, greedy_sol = greedy_degree_bcp(graph)

    # Khởi tạo cận trên H từ thuật toán tham lam
    start_time = time.perf_counter()

    if solver == "cpsat" and HAS_ORTOOLS_CPSAT:
        res = solve_bcp_ortools_cpsat(
            graph,
            time_limit_sec=timeout,
            upper_bound=greedy_span,
            lower_bound=lb,
        )
    else:
        # Mặc định sử dụng POP-S-B Incremental SAT
        res = solve_bcp_incremental_order_sat(
            graph,
            initial_ub=greedy_span,
            lb=lb,
            time_limit_sec=timeout,
        )

    elapsed = time.perf_counter() - start_time

    # Nếu solver không tìm được nghiệm tốt hơn greedy hoặc nghiệm ban đầu đã tối ưu
    if not res.best_solution and greedy_sol:
        best_solution = greedy_sol
        best_span = greedy_span
        is_opt = greedy_span <= lb or res.is_optimal
    else:
        best_solution = res.best_solution
        best_span = res.best_ub
        is_opt = res.is_optimal

    # Kiểm tra tính tương thích điện từ tuyệt đối (chống can nhiễu)
    is_valid, msg = validate_coloring(graph, best_solution)
    if not is_valid:
        raise ValueError(f"Vi phạm can nhiễu điện từ trong phân bổ tần số: {msg}")

    # Tiết kiệm phổ tần so với quy hoạch tham lam ban đầu
    savings = 0.0
    if greedy_span > 0:
        savings = round(((greedy_span - best_span) / greedy_span) * 100, 2)

    return FAPResult(
        network_name=network_name,
        num_cells=graph.num_vertices,
        num_interference_pairs=len(graph.edges),
        spectrum_span=best_span,
        lower_bound=lb,
        greedy_span=greedy_span,
        channel_assignment=best_solution,
        is_optimal=is_opt,
        is_interference_free=is_valid,
        runtime_sec=round(elapsed, 4),
        spectrum_saving_percent=savings,
    )


def format_fap_report(res: FAPResult) -> str:
    lines = [
        "=" * 70,
        f"KẾT QUẢ QUY HOẠCH TẦN SỐ VÔ TUYẾN (FAP) - MẠNG {res.network_name}",
        "=" * 70,
        f"Số lượng trạm phát sóng (Cells)      : {res.num_cells}",
        f"Số cặp ràng buộc can nhiễu (Edges)   : {res.num_interference_pairs}",
        f"Cận dưới lý thuyết phổ tần (LB)      : {res.lower_bound}",
        f"Phổ tần theo thuật toán tham lam (H) : {res.greedy_span}",
        f"Phổ tần tối ưu đạt được (K*)         : {res.spectrum_span}",
        f"Trạng thái nghiệm                    : {'TỐI ƯU TUYỆT ĐỐI (OPTIMAL)' if res.is_optimal else 'KHẢ THI (FEASIBLE)'}",
        f"Tương thích điện từ (Không can nhiễu): {'ĐẠT CHUẨN (VALID)' if res.is_interference_free else 'VI PHẠM'}",
        f"Tỉ lệ tiết kiệm băng thông phổ       : {res.spectrum_saving_percent}%",
        f"Thời gian tính toán                  : {res.runtime_sec * 1000:.2f} ms",
        "-" * 70,
        "PHÂN BỔ KÊNH TẦN SỐ CHO TỪNG TRẠM PHÁT SÓNG (Channel Mapping):",
    ]

    # In phân bổ theo nhóm dòng 10 trạm
    cells = sorted(res.channel_assignment.keys())
    for i in range(0, len(cells), 8):
        chunk = cells[i : i + 8]
        items = [f"Cell {c:02d}: Ch {res.channel_assignment[c]:02d}" for c in chunk]
        lines.append("  " + " | ".join(items))

    lines.append("=" * 70)
    return "\n".join(lines)


def run_all_mscap_benchmarks(data_dir: str = "data", output_csv: str = "results/benchmark_mscap.csv"):
    """Đo kiểm toàn bộ các bài toán MS-CAP trong thư mục data và xuất file CSV."""
    import csv

    dir_path = Path(data_dir)
    files = sorted(dir_path.glob("c*.col"))
    if not files:
        print(f"Không tìm thấy file MS-CAP nào trong '{data_dir}'")
        return

    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    headers = [
        "network",
        "num_cells",
        "num_constraints",
        "LB",
        "greedy_H",
        "optimal_span",
        "is_optimal",
        "is_valid",
        "runtime_ms",
        "spectrum_saved_pct",
    ]

    print(f"Bắt đầu đo kiểm {len(files)} bài toán MS-CAP...")
    rows = []

    for f in files:
        name, graph = load_fap_network(f)
        res = solve_fap(graph, network_name=name)
        rows.append(
            {
                "network": res.network_name,
                "num_cells": res.num_cells,
                "num_constraints": res.num_interference_pairs,
                "LB": res.lower_bound,
                "greedy_H": res.greedy_span,
                "optimal_span": res.spectrum_span,
                "is_optimal": res.is_optimal,
                "is_valid": res.is_interference_free,
                "runtime_ms": round(res.runtime_sec * 1000, 2),
                "spectrum_saved_pct": res.spectrum_saving_percent,
            }
        )
        print(
            f"  {res.network_name:<12}: Cells={res.num_cells:<2} Constrs={res.num_interference_pairs:<3} "
            f"K*={res.spectrum_span:<2} (LB={res.lower_bound}) in {res.runtime_sec * 1000:>6.2f} ms"
        )

    with open(out_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nĐã lưu kết quả đo kiểm MS-CAP vào: {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Frequency Assignment Problem (FAP) Solver")
    parser.add_argument("--instance", type=str, default="data/c21_1_d1.col", help="Đường dẫn file .col")
    parser.add_argument("--solver", choices=["pop_s_b", "cpsat"], default="pop_s_b", help="Thuật toán giải")
    parser.add_argument("--all-mscap", action="store_true", help="Chạy đo kiểm toàn bộ 20 bài toán MS-CAP")
    parser.add_argument("--output", type=str, default="results/benchmark_mscap.csv", help="File CSV đầu ra")

    args = parser.parse_args()

    if args.all_mscap:
        run_all_mscap_benchmarks(output_csv=args.output)
    else:
        name, graph = load_fap_network(args.instance)
        res = solve_fap(graph, network_name=name, solver=args.solver)
        print(format_fap_report(res))


if __name__ == "__main__":
    main()
