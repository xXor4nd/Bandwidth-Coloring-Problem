"""
scripts/plot_mscap_charts.py: Publication plots for Minimum Span Cellular Assignment
Problem (MS-CAP) / Frequency Assignment Problem (FAP).

Generates:
1. plots/mscap/mscap_spectrum_saving.png / .pdf
   Dual bar chart comparing Greedy Baseline Span vs SAT Optimal Span with % spectrum savings.
2. plots/mscap/mscap_channel_allocation.png / .pdf
   Cellular channel frequency allocation map for c21 and c55 networks.
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

venv_site = PROJECT_ROOT / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

import cnsplots as cns
from src.applications.frequency_assignment import load_fap_network, solve_fap


def plot_spectrum_savings(csv_path: Path, output_dir: Path):
    df = pd.read_csv(csv_path)

    # Sort instances naturally
    def sort_key(name):
        parts = name.split("_")
        prefix = int(parts[0].replace("c", ""))
        idx = int(parts[1])
        d_val = int(parts[2].replace("d", ""))
        return prefix, idx, d_val

    df["sort_order"] = df["network"].apply(sort_key)
    df = df.sort_values("sort_order").reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(10.5, 5.0), dpi=300)

    x = np.arange(len(df))
    width = 0.38

    bars_greedy = ax.bar(
        x - width / 2,
        df["greedy_H"],
        width,
        label="Greedy Span ($H$)",
        color="#b0bec5",
        edgecolor="#78909c",
        linewidth=1.0,
        alpha=0.85,
    )
    bars_opt = ax.bar(
        x + width / 2,
        df["optimal_span"],
        width,
        label="SAT Optimal Span ($K^*$)",
        color="#1f77b4",
        edgecolor="#0d47a1",
        linewidth=1.0,
    )

    # Annotate savings
    for i, row in df.iterrows():
        saving = row["spectrum_saved_pct"]
        if saving > 0:
            ax.annotate(
                f"-{saving:.1f}%",
                xy=(x[i] + width / 2, row["optimal_span"]),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
                fontweight="bold",
                color="#0d47a1",
            )

    ax.set_xticks(x)
    ax.set_xticklabels(df["network"], rotation=45, ha="right", fontsize=8.5)
    ax.set_ylabel("Frequency Channels (Spectrum Span)", fontsize=10, fontweight="bold")
    ax.set_title(
        "Industrial Frequency Assignment (MS-CAP): Spectrum Span Reduction",
        fontsize=11,
        fontweight="bold",
        pad=10,
    )
    ax.set_ylim(0, max(df["greedy_H"]) * 1.25)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(frameon=True, facecolor="white", edgecolor="#cfd8dc", fontsize=9)

    plt.tight_layout()
    output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / "mscap_spectrum_saving.png", dpi=300)
    fig.savefig(output_dir / "mscap_spectrum_saving.pdf")
    plt.close(fig)
    print(f"Saved: {output_dir / 'mscap_spectrum_saving.png'}")


def plot_channel_allocation(data_dir: Path, output_dir: Path):
    instances = ["c21_1_d1", "c55_1_d1"]
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.5), dpi=300, sharey=True)

    colors = [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728",
        "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22",
    ]

    for ax, inst in zip(axes, instances):
        col_file = data_dir / f"{inst}.col"
        if not col_file.is_file():
            continue

        net_name, graph = load_fap_network(str(col_file))
        res = solve_fap(graph, network_name=net_name)

        cells = sorted(res.channel_assignment.keys())
        freqs = [res.channel_assignment[c] for c in cells]
        bar_colors = [colors[(f - 1) % len(colors)] for f in freqs]

        ax.bar(cells, freqs, color=bar_colors, edgecolor="black", linewidth=0.5, width=0.7)
        ax.axhline(res.spectrum_span, color="#d62728", linestyle="--", linewidth=1.2, label=f"Max Span = {res.spectrum_span}")
        ax.set_title(f"Network: {inst} ({res.num_cells} cells, Span $K^*={res.spectrum_span}$)", fontsize=10, fontweight="bold")
        ax.set_xlabel("Cell / Base Station ID", fontsize=9)
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        ax.legend(loc="upper right", fontsize=8.5)

    axes[0].set_ylabel("Assigned Frequency Channel $f_c$", fontsize=10, fontweight="bold")
    plt.suptitle("Optimal Cellular Frequency Allocation (100% Interference-Free)", fontsize=11, fontweight="bold")
    plt.tight_layout()

    output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / "mscap_channel_allocation.png", dpi=300)
    fig.savefig(output_dir / "mscap_channel_allocation.pdf")
    plt.close(fig)
    print(f"Saved: {output_dir / 'mscap_channel_allocation.png'}")


def main():
    csv_file = PROJECT_ROOT / "results" / "benchmark_mscap.csv"
    data_dir = PROJECT_ROOT / "data"
    out_dir = PROJECT_ROOT / "paper" / "figures"

    if csv_file.is_file():
        plot_spectrum_savings(csv_file, out_dir)
    plot_channel_allocation(data_dir, out_dir)


if __name__ == "__main__":
    main()
