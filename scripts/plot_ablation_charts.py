"""
scripts/plot_ablation_charts.py: Generate publication-grade scientific plots using cnsplots
for SAT Ablation Studies on Bandwidth Coloring Problem (BCP).

Supports:
1. Incremental vs. Non-Incremental SAT Solving Comparison (CDCL Learned Clause preservation).
2. At-Most-One (AMO) Encoding Ablation on ASS-S-B (Pairwise, Binary, SeqCounter, Product, Commander).
3. Trade-off Analysis: Auxiliary Variables vs. Clause Count vs. Solving Time.
4. Composite 4-Panel Figure for Elsevier cas-sc template.
"""

import argparse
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

AMO_STYLES = {
    "Incremental_Pairwise": {
        "label": "Pairwise (O(K^2) clauses, 0 vars)",
        "color": "#d62728",  # Red
        "marker": "o",
        "linestyle": "-",
    },
    "AMO_Binary": {
        "label": "Binary / Bitwise (O(K log K))",
        "color": "#1f77b4",  # Blue
        "marker": "s",
        "linestyle": "--",
    },
    "AMO_SeqCounter": {
        "label": "Sequential Counter (O(K))",
        "color": "#2ca02c",  # Green
        "marker": "^",
        "linestyle": "-.",
    },
    "AMO_Product": {
        "label": "Product Encoding (Chen 2010)",
        "color": "#ff7f0e",  # Orange
        "marker": "D",
        "linestyle": "-",
    },
    "AMO_Commander": {
        "label": "Commander (Klieber 2007)",
        "color": "#9467bd",  # Purple
        "marker": "v",
        "linestyle": ":",
    },
}

INC_STYLES = {
    "Incremental_Assump": {
        "label": "POP-S-B (Incremental - Assumptions)",
        "color": "#1f77b4",
        "marker": "o",
        "linestyle": "-",
    },
    "Incremental_Clause": {
        "label": "POP-S-B (Incremental - Unit Clauses)",
        "color": "#17becf",
        "marker": "^",
        "linestyle": "--",
    },
    "Non_Incremental": {
        "label": "POP-S-B (Non-Incremental)",
        "color": "#d62728",
        "marker": "s",
        "linestyle": ":",
    },
}


def natural_sort_key(name: str) -> tuple[int, str]:
    num_match = re.search(r"\d+", name)
    num = int(num_match.group()) if num_match else 0
    alpha = re.sub(r"^\w+\d+", "", name)
    return num, alpha


def load_ablation_data(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["runtime_sec"] = pd.to_numeric(df["runtime_sec"], errors="coerce")
    df["is_optimal"] = df["is_optimal"].astype(bool)
    df["num_clauses_or_constraints"] = pd.to_numeric(df["num_clauses_or_constraints"], errors="coerce")
    df["num_vars"] = pd.to_numeric(df["num_vars"], errors="coerce")
    return df


def plot_incremental_comparison(df: pd.DataFrame, output_dir: Path):
    """So sánh cơ chế giải Incremental vs Non-Incremental trên POP-S-B."""
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)

    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}

    pop_df = df[df["solver"] == "POP-S-B"]

    for mode in ["Incremental_Assump", "Incremental_Clause", "Non_Incremental"]:
        sub = pop_df[pop_df["mode"] == mode].copy()
        if sub.empty:
            continue
        sub["order"] = sub["instance"].map(inst_order)
        sub = sub.sort_values("order")

        style = INC_STYLES.get(mode, {"label": mode, "color": None, "marker": "o", "linestyle": "-"})
        ax.plot(
            sub["instance"],
            sub["runtime_sec"].clip(lower=1e-3),
            label=style["label"],
            color=style["color"],
            marker=style["marker"],
            linestyle=style["linestyle"],
            linewidth=2.0,
            markersize=5,
        )

    ax.set_yscale("log")
    ax.set_xlabel("GEOM Graph Instances", fontsize=10, fontweight="bold")
    ax.set_ylabel("Runtime (seconds, log scale)", fontsize=10, fontweight="bold")
    ax.set_title("Incremental vs Non-Incremental SAT Solving (POP-S-B)", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(instances)))
    ax.set_xticklabels(instances, rotation=45, ha="right", fontsize=8.5)
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=8.5, framealpha=0.9)

    plt.tight_layout()
    cns.savefig(output_dir / "ablation_incremental.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "ablation_incremental.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: ablation_incremental.png and ablation_incremental.pdf")


def plot_amo_clause_scaling(df: pd.DataFrame, output_dir: Path):
    """So sánh số lượng mệnh đề sinh ra bởi 5 phương pháp mã hóa At-Most-One (AMO)."""
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)

    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}

    ass_df = df[df["solver"] == "ASS-S-B"]

    for mode, style in AMO_STYLES.items():
        sub = ass_df[ass_df["mode"] == mode].copy()
        if sub.empty:
            continue
        sub["order"] = sub["instance"].map(inst_order)
        sub = sub.sort_values("order")

        ax.plot(
            sub["instance"],
            sub["num_clauses_or_constraints"],
            label=style["label"],
            color=style["color"],
            marker=style["marker"],
            linestyle=style["linestyle"],
            linewidth=2.0,
            markersize=5,
        )

    ax.set_yscale("log")
    ax.set_xlabel("GEOM Graph Instances", fontsize=10, fontweight="bold")
    ax.set_ylabel("Number of Clauses (log scale)", fontsize=10, fontweight="bold")
    ax.set_title("AMO Encoding Ablation: Number of Clauses on ASS-S-B", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(instances)))
    ax.set_xticklabels(instances, rotation=45, ha="right", fontsize=8.5)
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=8.5, framealpha=0.9)

    plt.tight_layout()
    cns.savefig(output_dir / "ablation_amo_clauses.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "ablation_amo_clauses.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: ablation_amo_clauses.png and ablation_amo_clauses.pdf")


def plot_amo_variable_tradeoff(df: pd.DataFrame, output_dir: Path):
    """So sánh số biến phụ sinh thêm giữa các kỹ thuật AMO."""
    cns.setup_matplotlib()
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)

    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}

    ass_df = df[df["solver"] == "ASS-S-B"]

    for mode, style in AMO_STYLES.items():
        sub = ass_df[ass_df["mode"] == mode].copy()
        if sub.empty:
            continue
        sub["order"] = sub["instance"].map(inst_order)
        sub = sub.sort_values("order")

        ax.plot(
            sub["instance"],
            sub["num_vars"],
            label=style["label"],
            color=style["color"],
            marker=style["marker"],
            linestyle=style["linestyle"],
            linewidth=2.0,
            markersize=5,
        )

    ax.set_yscale("log")
    ax.set_xlabel("GEOM Graph Instances", fontsize=10, fontweight="bold")
    ax.set_ylabel("Number of Variables (log scale)", fontsize=10, fontweight="bold")
    ax.set_title("AMO Encoding Ablation: Total Variables on ASS-S-B", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(instances)))
    ax.set_xticklabels(instances, rotation=45, ha="right", fontsize=8.5)
    ax.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=8.5, framealpha=0.9)

    plt.tight_layout()
    cns.savefig(output_dir / "ablation_amo_variables.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "ablation_amo_variables.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: ablation_amo_variables.png and ablation_amo_variables.pdf")


def plot_ablation_multipanel(df: pd.DataFrame, output_dir: Path):
    """Tạo biểu đồ tổng hợp 4 bảng chuẩn CNS cho nghiên cứu Ablation SAT."""
    cns.setup_matplotlib()
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), dpi=300)

    instances = sorted(df["instance"].unique(), key=natural_sort_key)
    inst_order = {inst: idx for idx, inst in enumerate(instances)}

    pop_df = df[df["solver"] == "POP-S-B"]
    ass_df = df[df["solver"] == "ASS-S-B"]

    # Panel A: Incremental vs Non-Incremental Runtime
    ax_a = axes[0, 0]
    for mode in ["Incremental_Assump", "Incremental_Clause", "Non_Incremental"]:
        sub = pop_df[pop_df["mode"] == mode].copy()
        if not sub.empty:
            sub["order"] = sub["instance"].map(inst_order)
            sub = sub.sort_values("order")
            style = INC_STYLES.get(mode, {"label": mode, "color": None, "marker": "o", "linestyle": "-"})
            ax_a.plot(sub["instance"], sub["runtime_sec"].clip(lower=1e-3), label=style["label"], color=style["color"], marker=style["marker"], linewidth=1.8, markersize=4)
    ax_a.set_yscale("log")
    ax_a.set_xlabel("Instances", fontsize=9, fontweight="bold")
    ax_a.set_ylabel("Runtime (s, log scale)", fontsize=9, fontweight="bold")
    ax_a.set_title("Incremental vs Non-Incremental Runtime (POP-S-B)", fontsize=10, fontweight="bold")
    ax_a.set_xticks(range(len(instances)))
    ax_a.set_xticklabels(instances, rotation=45, ha="right", fontsize=8)
    ax_a.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_a.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    plt.sca(ax_a)
    cns.add_panel_label("a", pad_left=15, pad_top=5)

    # Panel B: Speedup Factor (Non-inc / Inc)
    ax_b = axes[0, 1]
    noninc_sub = pop_df[pop_df["mode"] == "Non_Incremental"].set_index("instance")["runtime_sec"]
    inc_sub = pop_df[pop_df["mode"] == "Incremental_Assump"].set_index("instance")["runtime_sec"]
    common_inst = [inst for inst in instances if inst in noninc_sub.index and inst in inc_sub.index]
    if common_inst:
        speedup = [noninc_sub[inst] / max(1e-4, inc_sub[inst]) for inst in common_inst]
        ax_b.bar(common_inst, speedup, color="#2ca02c", alpha=0.8, edgecolor="black", linewidth=0.6)
        ax_b.axhline(1.0, color="red", linestyle="--", linewidth=1.2, label="Baseline (1.0x)")
        ax_b.set_xlabel("Instances", fontsize=9, fontweight="bold")
        ax_b.set_ylabel("Speedup Ratio (Non-Inc / Inc)", fontsize=9, fontweight="bold")
        ax_b.set_title("Incremental SAT Speedup Ratio", fontsize=10, fontweight="bold")
        ax_b.set_xticks(range(len(common_inst)))
        ax_b.set_xticklabels(common_inst, rotation=45, ha="right", fontsize=8)
        ax_b.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
        ax_b.legend(loc="upper right", fontsize=8)
    plt.sca(ax_b)
    cns.add_panel_label("b", pad_left=15, pad_top=5)

    # Panel C: AMO Clause Scaling
    ax_c = axes[1, 0]
    for mode, style in AMO_STYLES.items():
        sub = ass_df[ass_df["mode"] == mode].copy()
        if not sub.empty:
            sub["order"] = sub["instance"].map(inst_order)
            sub = sub.sort_values("order")
            ax_c.plot(sub["instance"], sub["num_clauses_or_constraints"], label=style["label"], color=style["color"], marker=style["marker"], linewidth=1.8, markersize=4)
    ax_c.set_yscale("log")
    ax_c.set_xlabel("Instances", fontsize=9, fontweight="bold")
    ax_c.set_ylabel("Number of Clauses (log scale)", fontsize=9, fontweight="bold")
    ax_c.set_title("AMO Encoding: Clause Count on ASS-S-B", fontsize=10, fontweight="bold")
    ax_c.set_xticks(range(len(instances)))
    ax_c.set_xticklabels(instances, rotation=45, ha="right", fontsize=8)
    ax_c.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_c.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    plt.sca(ax_c)
    cns.add_panel_label("c", pad_left=15, pad_top=5)

    # Panel D: AMO Variables
    ax_d = axes[1, 1]
    for mode, style in AMO_STYLES.items():
        sub = ass_df[ass_df["mode"] == mode].copy()
        if not sub.empty:
            sub["order"] = sub["instance"].map(inst_order)
            sub = sub.sort_values("order")
            ax_d.plot(sub["instance"], sub["num_vars"], label=style["label"], color=style["color"], marker=style["marker"], linewidth=1.8, markersize=4)
    ax_d.set_yscale("log")
    ax_d.set_xlabel("Instances", fontsize=9, fontweight="bold")
    ax_d.set_ylabel("Total Variables (log scale)", fontsize=9, fontweight="bold")
    ax_d.set_title("AMO Encoding: Decision Variables on ASS-S-B", fontsize=10, fontweight="bold")
    ax_d.set_xticks(range(len(instances)))
    ax_d.set_xticklabels(instances, rotation=45, ha="right", fontsize=8)
    ax_d.grid(True, which="both", linestyle="--", linewidth=0.5, alpha=0.6)
    ax_d.legend(loc="upper left", fontsize=7.5, framealpha=0.9)
    plt.sca(ax_d)
    cns.add_panel_label("d", pad_left=15, pad_top=5)

    plt.tight_layout()
    cns.savefig(output_dir / "ablation_multipanel.png", fig=fig, dpi=300)
    cns.savefig(output_dir / "ablation_multipanel.pdf", fig=fig)
    plt.close(fig)
    print("  -> Saved: ablation_multipanel.png and ablation_multipanel.pdf")


def main():
    parser = argparse.ArgumentParser(description="Generate Scientific SAT Ablation Plots using cnsplots")
    parser.add_argument("--csv", type=str, default="results/benchmark_geom_ablation.csv", help="Input ablation CSV path")
    parser.add_argument("--output-dir", type=str, default="plots/ablation", help="Directory to save ablation plots")

    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"Error: CSV file not found at '{csv_path}'")
        return

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("GENERATING SAT ABLATION SCIENTIFIC CHARTS (cnsplots)")
    print(f"Input CSV  : {csv_path}")
    print(f"Output Dir : {output_dir}")
    print("=" * 70)

    df = load_ablation_data(str(csv_path))
    if df.empty:
        print("Warning: CSV file is empty. No plots generated.")
        return

    print(f"Loaded {len(df)} runs across {len(df['instance'].unique())} instances and {len(df['mode'].unique())} modes.")

    # 1. Incremental vs Non-Incremental
    print("\n[1/4] Generating Incremental vs Non-Incremental Comparison...")
    plot_incremental_comparison(df, output_dir)

    # 2. AMO Clauses
    print("\n[2/4] Generating AMO Clause Scaling Comparison...")
    plot_amo_clause_scaling(df, output_dir)

    # 3. AMO Variables
    print("\n[3/4] Generating AMO Variable Trade-off Comparison...")
    plot_amo_variable_tradeoff(df, output_dir)

    # 4. Multi-panel Composite Figure
    print("\n[4/4] Generating Composite 4-Panel Ablation Figure...")
    plot_ablation_multipanel(df, output_dir)

    print("\n" + "=" * 70)
    print(f"ALL SAT ABLATION CHARTS SUCCESSFULLY GENERATED IN: {output_dir}")
    print("=" * 70)


if __name__ == "__main__":
    main()

