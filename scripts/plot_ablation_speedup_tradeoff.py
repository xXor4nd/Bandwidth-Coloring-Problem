import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

# Setup publication style
plt.rcParams.update({
    'font.size': 10,
    'font.family': 'sans-serif',
    'axes.labelsize': 10,
    'axes.titlesize': 11,
    'xtick.labelsize': 8.8,
    'ytick.labelsize': 9.5,
    'figure.titlesize': 12,
})

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3), dpi=300)

# --- Panel (a): Speedup Ratios ---
categories = [
    'POP-S-B\nInc. Assump.\n(vs Non-Inc)',
    'ASS-S-B\nInc. Pairwise\n(vs Non-Inc)',
    'Commander\nAMO\n(vs Pairwise)',
    'SeqCounter\nAMO\n(vs Pairwise)',
    'Product\nAMO\n(vs Pairwise)',
    'Binary\nAMO\n(vs Pairwise)',
]
# POP-S-B: 40.52 / 10.85 = 3.73x
# ASS-S-B Pairwise: 43.25 / 51.84 = 0.83x
# AMO vs Pairwise (51.84s): Commander 26.74 (1.94x), SeqCounter 37.52 (1.38x), Product 37.69 (1.38x), Binary 42.60 (1.22x)
speedups = [3.73, 0.83, 1.94, 1.38, 1.38, 1.22]
colors = ['#2980b9', '#c0392b', '#8e44ad', '#27ae60', '#d35400', '#16a085']

bars = ax1.bar(categories, speedups, color=colors, width=0.58, edgecolor='#2c3e50', linewidth=1.2)
ax1.axhline(1.0, color='#7f8c8d', linestyle='--', linewidth=1.5, label='Baseline (1.0x)')
ax1.axvline(1.5, color='#bdc3c7', linestyle=':', linewidth=1.3)
ax1.set_ylabel('Speedup Factor (x times faster)', fontweight='bold')
ax1.set_title('(a) Runtime Speedup over Standard Baselines', fontweight='bold', pad=10)
ax1.set_ylim(0, 4.35)
ax1.grid(axis='y', linestyle=':', alpha=0.6)

for bar in bars:
    yval = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2.0, yval + 0.08, f'{yval:.2f}x', ha='center', va='bottom', fontweight='bold', fontsize=9.2)

ax1.legend(loc='upper right', frameon=True, fontsize=9)

# --- Panel (b): AMO Clause Reduction vs Runtime Trade-off ---
amo_names = ['Commander', 'SeqCounter', 'Product', 'Binary', 'Pairwise (Base)']
clause_red = [48.2, 36.5, 32.1, 19.4, 0.0]
opt_runtimes = [26.74, 37.52, 37.69, 42.60, 51.84]

y_pos = np.arange(len(amo_names))
height = 0.38

bars1 = ax2.barh(y_pos - height/2, clause_red, height=height, color='#2980b9', edgecolor='#1b4f72', label='Clause Reduction (%)')
ax2.set_xlabel('Clause Reduction (%)', fontweight='bold', color='#1b4f72')
ax2.set_yticks(y_pos)
ax2.set_yticklabels(amo_names, fontweight='bold')
ax2.set_xlim(0, 58)
ax2.grid(axis='x', linestyle=':', alpha=0.6)

# Second x-axis for runtime
ax2_twin = ax2.twiny()
bars2 = ax2_twin.barh(y_pos + height/2, opt_runtimes, height=height, color='#e67e22', edgecolor='#b95e04', label='Mean Opt. Runtime (s)')
ax2_twin.set_xlabel('Mean Opt. Runtime (seconds)', fontweight='bold', color='#b95e04')
ax2_twin.set_xlim(0, 65)

# Legends combined - placed cleanly below x-axis so it never overlaps any bar or label
lines1, labels1 = ax2.get_legend_handles_labels()
lines2, labels2 = ax2_twin.get_legend_handles_labels()
ax2_twin.legend(
    lines1 + lines2,
    labels1 + labels2,
    loc='upper center',
    bbox_to_anchor=(0.5, -0.22),
    ncol=2,
    frameon=True,
    fontsize=8.5,
)
ax2.set_title('(b) AMO Clause Reduction vs. Solving Speed', fontweight='bold', pad=22)

plt.tight_layout()
out_dir = Path('paper/figures')
out_dir.mkdir(parents=True, exist_ok=True)
plt.savefig(out_dir / 'ablation_speedup_and_tradeoff.pdf', bbox_inches='tight')
plt.savefig(out_dir / 'ablation_speedup_and_tradeoff.png', bbox_inches='tight', dpi=300)
plt.close(fig)

print('Successfully generated updated ablation_speedup_and_tradeoff.pdf!')
