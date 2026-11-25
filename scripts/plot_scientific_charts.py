"""
scripts/plot_scientific_charts.py: Generate publication-grade scientific plots using cnsplots
for Bandwidth Coloring Problem (BCP) benchmark results.

Supports:
1. Cactus Plot (Cumulative Solved Instances vs Runtime, replicating Figure 2 in Faber et al.).
2. Model Scaling (Clauses/Constraints vs Graph Instances).
3. Runtime Comparison across Solvers (Log-scale runtime comparison).
4. Composite Multi-panel Figure (2x2 grid with panels A, B, C, D) for Elsevier cas-sc template.
"""

import argparse
import os
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Tự động nạp môi trường ảo myvenv
venv_site = PROJECT_ROOT / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

import cnsplots as cns

# Thiết lập bảng màu và nhãn chuẩn khoa học cho từng solver
SOLVER_STYLES = {
    "POP-S-B": {
        "label": "POP-S-B (Order SAT)",
        "color": "#1f77b4",  # Deep Blue
        "marker": "o",
        "linestyle": "-",
        "linewidth": 2.2,
    },
    "POPH-S-B": {
        "label": "POPH-S-B (Hybrid SAT)",
        "color": "#9467bd",  # Purple
        "marker": "s",
        "linestyle": "-",
        "linewidth": 2.0,
    },
    "ASS-S-B": {
        "label": "ASS-S-B (Direct SAT)",
        "color": "#d62728",  # Red (Baseline)
        "marker": "^",
        "linestyle": "--",
        "linewidth": 1.8,
    },
    "POP-I-B": {
        "label": "POP-I-B (Gurobi MIP)",
        "color": "#ff7f0e",  # Orange
        "marker": "D",
        "linestyle": "-.",
        "linewidth": 1.8,
    },
    "ASS-I-B": {
        "label": "ASS-I-B (Gurobi MIP)",
        "color": "#8c564b",  # Brown
        "marker": "v",
        "linestyle": ":",
        "linewidth": 1.6,
    },
    "CP-Model": {
        "label": "CPLEX CP Optimizer",
        "color": "#e377c2",  # Pink
        "marker": "p",
        "linestyle": "-.",
        "linewidth": 1.8,
    },
    "CP-SAT": {
        "label": "OR-Tools CP-SAT",
        "color": "#2ca02c",  # Green
        "marker": "P",
        "linestyle": "-",
        "linewidth": 2.2,
    },
}


def natural_sort_key(name: str) -> tuple[int, str]:
    num_match = re.search(r"\d+", name)
    num = int(num_match.group()) if num_match else 0
    alpha = re.sub(r"^\w+\d+", "", name)
    return num, alpha


def load_and_preprocess_data(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    # Chuẩn hóa kiểu dữ liệu
    df["runtime_sec"] = pd.to_numeric(df["runtime_sec"], errors="coerce")
    df["is_optimal"] = df["is_optimal"].astype(bool)
    df["num_clauses_or_constraints"] = pd.to_numeric(df["num_clauses_or_constraints"], errors="coerce")
    df["num_vars"] = pd.to_numeric(df["num_vars"], errors="coerce")
    return df


def plot_cactus(df: pd.DataFrame, output_dir: Path, timeout: float = 600.0):
    """
    Tái hiện Biểu đồ Cactus (Figure 2 trong bài báo Faber et al.) trên 33 bộ DIMACS GEOM:
    Trục X: Runtime (s) theo thang log.
    Trục Y: Số lượng bài toán tích lũy giải được tối ưu (# Solved Instances / 33).
    """
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)

    # Chỉ lọc 33 đồ thị DIMACS GEOM để đồng bộ với Table 1
    geom_df = df[df["instance"].astype(str).str.startswith("GEOM")].copy()
    if geom_df.empty:
        geom_df = df.copy()

    # Phân tách rõ từng cặp (solver, mode) để không gộp Gurobi POP-I-B và CPLEX POP-I-B
    solver_mode_configs = [
        ("POP-S-B", "Incremental_Assump", "POP-S-B (Order SAT)", "#1f77b4", "o", "-", 2.3),
        ("POPH-S-B", "Incremental", "POPH-S-B (Hybrid SAT)", "#9467bd", "s", "--", 2.0),
        ("CP-SAT", "Google_ORTools", "OR-Tools CP-SAT", "#2ca02c", "P", "-", 2.2),
        ("CP-Model", "CPLEX_CP", "IBM CPLEX CP", "#e377c2", "p", "-.", 1.8),
        ("ASS-S-B", "Incremental_Pairwise", "ASS-S-B (Direct SAT)", "#d62728", "^", "--", 1.8),
        ("ASS-I-B", "Gurobi_MIP", "Gurobi ASS-I-B (ILP)", "#8c564b", "v", ":", 1.8),
        ("POP-I-B", "Gurobi_MIP", "Gurobi POP-I-B (ILP)", "#ff7f0e", "D", "-.", 1.8),
        ("POP-I-B", "CPLEX_MIP", "CPLEX POP-I-B (ILP)", "#17becf", "X", ":", 1.8),
    ]

    for solver_name, mode_name, label, color, marker, linestyle, lw in solver_mode_configs:
        sub = geom_df[
            (geom_df["solver"] == solver_name)
            & (geom_df["mode"] == mode_name)
            & (geom_df["is_optimal"] == True)
        ]
        runtimes = sorted(sub["runtime_sec"].dropna().tolist())

        if not runtimes:
            continue

        x_vals = [max(1e-3, r) for r in runtimes]
        y_vals = list(range(1, len(runtimes) + 1))
        # Kéo dài đường ngang đến timeout để thể hiện plateau rõ ràng
        if x_vals[-1] < timeout:
            x_vals.append(timeout)
            y_vals.append(y_vals[-1])

        ax.step(
            x_vals,
            y_vals,
            where="post",
            label=f"{label} ({len(runtimes)}/33)",
            color=color,
            linestyle=linestyle,
            linewidth=lw,
            marker=marker,
            markersize=4.5,
            markevery=max(1, len(x_vals) // 7),
        )

    ax.axhline(33, color="#7f8c8d", linestyle=":", linewidth=1.2, alpha=0.8)
    ax.set_xscale("log")
    ax.set_xlim(left=5e-3, right=timeout)
    ax.set_ylim(0, 34)
    ax.set_xlabel("Runtime (seconds, log scale)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Cumulative Solved Instances (out of 33)", fontsize=10, fontweight="bold")
    ax.set_title("Cactus Plot: Cumulative Solved DIMACS GEOM Instances vs. Runtime", fontsize=11, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=8.0, framealpha=0.92, ncol=1)

    plt.tight_layout()
    cns.savefig(output_dir / "cactus_plot.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "cactus_plot.pdf", fig=fig)
    paper_fig_dir = PROJECT_ROOT / "paper" / "figures"
    if paper_fig_dir.is_dir():
        cns.savefig(paper_fig_dir / "cactus_plot.png", fig=fig, dpi=300)
        cns.savefig(paper_fig_dir / "cactus_plot.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: cactus_plot.png and cactus_plot.pdf (plots/ and paper/figures/)")


def plot_clause_scaling(df: pd.DataFrame, output_dir: Path):
    """
    Biểu đồ so sánh số lượng mệnh đề / ràng buộc (Clauses/Constraints) theo quy mô đồ thị:
    Minh chứng sự bùng nổ của ASS-S-B O(H |E| d_bar) so với POP-S-B O(H |E|).
    """
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=300)

    # Sắp xếp các đồ thị theo thứ tự tăng dần
    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}

    solvers_to_plot = ["ASS-S-B", "POP-S-B", "POPH-S-B", "CP-SAT"]

    for solver_name in solvers_to_plot:
        sub = df[df["solver"] == solver_name].copy()
        if sub.empty:
            continue
        sub["order"] = sub["instance"].map(inst_order)
        sub = sub.sort_values("order")

        style = SOLVER_STYLES.get(solver_name, {
            "label": solver_name,
            "color": None,
            "marker": "o",
            "linestyle": "-",
            "linewidth": 2.0,
        })

        ax.plot(
            sub["instance"],
            sub["num_clauses_or_constraints"],
            label=style["label"],
            color=style["color"],
            marker=style["marker"],
            linestyle=style["linestyle"],
            linewidth=style["linewidth"],
            markersize=5,
        )

    ax.set_yscale("log")
    ax.set_xlabel("GEOM Graph Instances", fontsize=10, fontweight="bold")
    ax.set_ylabel("Number of Clauses / Constraints (log scale)", fontsize=10, fontweight="bold")
    ax.set_title("Model Size Scaling: Number of Clauses / Constraints", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(instances)))
    ax.set_xticklabels(instances, rotation=45, ha="right", fontsize=8.5)
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=8.5, framealpha=0.9)

    plt.tight_layout()
    cns.savefig(output_dir / "clause_scaling.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "clause_scaling.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: clause_scaling.png and clause_scaling.pdf")


def plot_runtime_comparison(df: pd.DataFrame, output_dir: Path):
    """
    Biểu đồ so sánh thời gian chạy trên từng đồ thị (Runtime Comparison per Instance).
    """
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)

    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}

    solvers_to_plot = ["POP-S-B", "CP-SAT", "POP-I-B", "ASS-S-B"]

    for solver_name in solvers_to_plot:
        sub = df[df["solver"] == solver_name].copy()
        if sub.empty:
            continue
        sub["order"] = sub["instance"].map(inst_order)
        sub = sub.sort_values("order")

        style = SOLVER_STYLES.get(solver_name, {
            "label": solver_name,
            "color": None,
            "marker": "o",
            "linestyle": "-",
            "linewidth": 2.0,
        })

        ax.plot(
            sub["instance"],
            sub["runtime_sec"].clip(lower=1e-3),
            label=style["label"],
            color=style["color"],
            marker=style["marker"],
            linestyle=style["linestyle"],
            linewidth=style["linewidth"],
            markersize=5,
        )

    ax.set_yscale("log")
    ax.set_xlabel("GEOM Graph Instances", fontsize=10, fontweight="bold")
    ax.set_ylabel("Runtime (seconds, log scale)", fontsize=10, fontweight="bold")
    ax.set_title("Runtime Comparison across Graph Instances", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(instances)))
    ax.set_xticklabels(instances, rotation=45, ha="right", fontsize=8.5)
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=8.5, framealpha=0.9)

    plt.tight_layout()
    cns.savefig(output_dir / "runtime_comparison.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "runtime_comparison.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: runtime_comparison.png and runtime_comparison.pdf")


def plot_multipanel_figure(df: pd.DataFrame, output_dir: Path, timeout: float = 600.0):
    """
    Tạo biểu đồ tổng hợp 4 bảng (2x2 grid) với các nhãn A, B, C, D chuẩn Cell/Nature/Science (Elsevier).
    """
    cns.setup_matplotlib()
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), dpi=300)

    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}
    available_solvers = df["solver"].unique()

    # Panel A: Cactus Plot
    ax_a = axes[0, 0]
    for solver_name in available_solvers:
        style = SOLVER_STYLES.get(solver_name, {"label": solver_name, "color": None, "marker": "x", "linestyle": "-", "linewidth": 1.5})
        sub = df[(df["solver"] == solver_name) & (df["is_optimal"] == True)]
        runtimes = sorted(sub["runtime_sec"].tolist())
        if runtimes:
            ax_a.step(
                [max(1e-3, r) for r in runtimes],
                list(range(1, len(runtimes) + 1)),
                where="post",
                label=style["label"],
                color=style["color"],
                linestyle=style["linestyle"],
                linewidth=style["linewidth"],
            )
    ax_a.set_xscale("log")
    ax_a.set_xlim(left=1e-3, right=timeout)
    ax_a.set_xlabel("Runtime (s, log scale)", fontsize=9, fontweight="bold")
    ax_a.set_ylabel("Cumulative Solved Instances", fontsize=9, fontweight="bold")
    ax_a.set_title("Cactus Plot", fontsize=10, fontweight="bold")
    ax_a.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_a.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    cns.add_panel_label("a", pad_left=15, pad_top=5)

    # Panel B: Clause/Constraint Scaling
    ax_b = axes[0, 1]
    for s_name in ["ASS-S-B", "POP-S-B", "POPH-S-B", "CP-SAT"]:
        sub = df[df["solver"] == s_name].copy()
        if not sub.empty:
            sub["order"] = sub["instance"].map(inst_order)
            sub = sub.sort_values("order")
            style = SOLVER_STYLES.get(s_name, {"label": s_name, "color": None, "marker": "o", "linestyle": "-", "linewidth": 1.8})
            ax_b.plot(sub["instance"], sub["num_clauses_or_constraints"], label=style["label"], color=style["color"], marker=style["marker"], linewidth=1.8, markersize=4)
    ax_b.set_yscale("log")
    ax_b.set_xlabel("Instances", fontsize=9, fontweight="bold")
    ax_b.set_ylabel("Clauses / Constraints (log scale)", fontsize=9, fontweight="bold")
    ax_b.set_title("Model Size: Clauses / Constraints", fontsize=10, fontweight="bold")
    ax_b.set_xticks(range(len(instances)))
    ax_b.set_xticklabels(instances, rotation=45, ha="right", fontsize=8)
    ax_b.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_b.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    plt.sca(ax_b)
    cns.add_panel_label("b", pad_left=15, pad_top=5)

    # Panel C: Runtime per Instance
    ax_c = axes[1, 0]
    for s_name in ["POP-S-B", "CP-SAT", "POP-I-B", "ASS-S-B"]:
        sub = df[df["solver"] == s_name].copy()
        if not sub.empty:
            sub["order"] = sub["instance"].map(inst_order)
            sub = sub.sort_values("order")
            style = SOLVER_STYLES.get(s_name, {"label": s_name, "color": None, "marker": "o", "linestyle": "-", "linewidth": 1.8})
            ax_c.plot(sub["instance"], sub["runtime_sec"].clip(lower=1e-3), label=style["label"], color=style["color"], marker=style["marker"], linewidth=1.8, markersize=4)
    ax_c.set_yscale("log")
    ax_c.set_xlabel("Instances", fontsize=9, fontweight="bold")
    ax_c.set_ylabel("Runtime (s, log scale)", fontsize=9, fontweight="bold")
    ax_c.set_title("Runtime Comparison", fontsize=10, fontweight="bold")
    ax_c.set_xticks(range(len(instances)))
    ax_c.set_xticklabels(instances, rotation=45, ha="right", fontsize=8)
    ax_c.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_c.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    plt.sca(ax_c)
    cns.add_panel_label("c", pad_left=15, pad_top=5)

    # Panel D: Variable Scaling
    ax_d = axes[1, 1]
    for s_name in ["ASS-S-B", "POP-S-B", "POPH-S-B", "CP-SAT"]:
        sub = df[df["solver"] == s_name].copy()
        if not sub.empty:
            sub["order"] = sub["instance"].map(inst_order)
            sub = sub.sort_values("order")
            style = SOLVER_STYLES.get(s_name, {"label": s_name, "color": None, "marker": "s", "linestyle": "--", "linewidth": 1.8})
            ax_d.plot(sub["instance"], sub["num_vars"], label=style["label"], color=style["color"], marker=style["marker"], linewidth=1.8, markersize=4)
    ax_d.set_yscale("log")
    ax_d.set_xlabel("Instances", fontsize=9, fontweight="bold")
    ax_d.set_ylabel("Number of Variables (log scale)", fontsize=9, fontweight="bold")
    ax_d.set_title("Model Size: Decision Variables", fontsize=10, fontweight="bold")
    ax_d.set_xticks(range(len(instances)))
    ax_d.set_xticklabels(instances, rotation=45, ha="right", fontsize=8)
    ax_d.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_d.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    plt.sca(ax_d)
    cns.add_panel_label("d", pad_left=15, pad_top=5)

    plt.tight_layout()
    cns.savefig(output_dir / "multipanel_figure.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "multipanel_figure.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: multipanel_figure.png and multipanel_figure.pdf")


def main():
    parser = argparse.ArgumentParser(description="Generate Scientific Plots using cnsplots")
    parser.add_argument("--csv", type=str, default="results/benchmark_geom.csv", help="Input CSV path")
    parser.add_argument("--output-dir", type=str, default="plots", help="Directory to save plots")
    parser.add_argument("--timeout", type=float, default=600.0, help="Benchmark timeout in seconds")

    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"Error: CSV file not found at '{csv_path}'")
        return

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("GENERATING SCIENTIFIC PUBLICATION CHARTS (cnsplots)")
    print(f"Input CSV  : {csv_path}")
    print(f"Output Dir : {output_dir}")
    print("=" * 70)

    df = load_and_preprocess_data(str(csv_path))
    if df.empty:
        print("Warning: CSV file is empty. No plots generated.")
        return

    print(f"Loaded {len(df)} runs across {len(df['instance'].unique())} instances and {len(df['solver'].unique())} solvers.")

    # 1. Cactus Plot
    print("\n[1/4] Generating Cactus Plot...")
    plot_cactus(df, output_dir, timeout=args.timeout)

    # 2. Clause Scaling Plot
    print("\n[2/4] Generating Clause Scaling Plot...")
    plot_clause_scaling(df, output_dir)

    # 3. Runtime Comparison Plot
    print("\n[3/4] Generating Runtime Comparison Plot...")
    plot_runtime_comparison(df, output_dir)

    # 4. Multi-panel Composite Figure
    print("\n[4/4] Generating Multi-panel Composite Figure (4-panel)...")
    plot_multipanel_figure(df, output_dir, timeout=args.timeout)

    print("\n" + "=" * 70)
    print(f"ALL SCIENTIFIC CHARTS SUCCESSFULLY GENERATED IN: {output_dir}")
    print("=" * 70)


if __name__ == "__main__":
    main()

