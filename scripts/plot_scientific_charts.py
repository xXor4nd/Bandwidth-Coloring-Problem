"""
scripts/plot_scientific_charts.py: Generate the cross-paradigm Cactus Plot
for the 33 DIMACS GEOM benchmark instances.
"""

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

venv_site = PROJECT_ROOT / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

import cnsplots as cns


def load_and_preprocess_data(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["runtime_sec"] = pd.to_numeric(df["runtime_sec"], errors="coerce")
    df["is_optimal"] = df["is_optimal"].astype(bool)
    return df


def plot_cactus(df: pd.DataFrame, output_dir: Path, timeout: float = 600.0):
    """Plot cumulative solved DIMACS GEOM instances vs. log-scale runtime."""
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=300)

    geom_df = df[df["instance"].astype(str).str.startswith("GEOM")].copy()
    if geom_df.empty:
        geom_df = df.copy()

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
    output_dir.mkdir(parents=True, exist_ok=True)
    cns.savefig(output_dir / "cactus_plot.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "cactus_plot.pdf", fig=fig)
    plt.close(fig)
    print(f"Saved cactus_plot.pdf and cactus_plot.png to {output_dir}")


def main():
    parser = argparse.ArgumentParser(description="Generate Cross-Paradigm Cactus Plot")
    parser.add_argument("--csv", type=str, default="results/benchmark_geom.csv", help="Input CSV path")
    parser.add_argument("--output-dir", type=str, default="paper/figures", help="Directory to save cactus plot")
    parser.add_argument("--timeout", type=float, default=600.0, help="Benchmark timeout in seconds")

    args = parser.parse_args()
    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"Error: CSV file not found at '{csv_path}'")
        return

    df = load_and_preprocess_data(str(csv_path))
    if not df.empty:
        plot_cactus(df, Path(args.output_dir), timeout=args.timeout)


if __name__ == "__main__":
    main()
