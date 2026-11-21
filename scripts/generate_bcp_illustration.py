import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path

# Setup publication style
plt.rcParams.update({
    'font.size': 11,
    'font.family': 'sans-serif',
    'axes.labelsize': 11,
    'axes.titlesize': 12,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'figure.titlesize': 13,
})

Path('paper/figures').mkdir(parents=True, exist_ok=True)
Path('plots').mkdir(parents=True, exist_ok=True)

# =========================================================================
# FIGURE 1: BCP Problem Illustration, Feasible Coloring (K=6) & Order Ladder
# =========================================================================
fig = plt.figure(figsize=(14.0, 4.4), dpi=300)
gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.15, 1.2])

# --- Panel (a): Input graph with distance weights ---
ax1 = fig.add_subplot(gs[0])
ax1.set_title(r'(a) BCP Graph with Edge Distances $d(u, v)$', fontweight='bold', pad=12)
ax1.set_xlim(-0.25, 1.25)
ax1.set_ylim(-0.35, 1.25)
ax1.axis('off')

# Node positions: square layout
pos = {'A': (0.1, 0.95), 'B': (0.9, 0.95), 'C': (0.9, 0.15), 'D': (0.1, 0.15)}
edges = [
    ('A', 'B', 'd=2'),
    ('B', 'C', 'd=3'),
    ('C', 'D', 'd=1'),
    ('D', 'A', 'd=2'),
    ('A', 'C', 'd=1'),
]

# Draw edges
for u, v, lbl in edges:
    x1, y1 = pos[u]
    x2, y2 = pos[v]
    ax1.plot([x1, x2], [y1, y2], color='#555555', linewidth=2.2, zorder=1)
    # Edge weight label
    xm, ym = (x1 + x2)/2, (y1 + y2)/2
    if (u, v) == ('A', 'C'):
        xm += 0.08
        ym += 0.08
    elif (u, v) == ('A', 'B'):
        ym += 0.08
    elif (u, v) == ('C', 'D'):
        ym -= 0.08
    elif (u, v) == ('A', 'D') or (u, v) == ('D', 'A'):
        xm -= 0.11
    elif (u, v) == ('B', 'C'):
        xm += 0.11
    ax1.text(xm, ym, lbl, fontsize=10.0, fontweight='bold', color='#c0392b',
             ha='center', va='center', bbox=dict(boxstyle='round,pad=0.2', facecolor='#fff2f2', edgecolor='#c0392b', alpha=0.9))

# Draw nodes
for name, (x, y) in pos.items():
    circle = plt.Circle((x, y), 0.11, facecolor='#ecf0f1', edgecolor='#2c3e50', linewidth=2.0, zorder=2)
    ax1.add_patch(circle)
    ax1.text(x, y, name, fontsize=11.5, fontweight='bold', ha='center', va='center', color='#2c3e50', zorder=3)

# Note on classical GCP vs BCP
ax1.text(0.5, -0.22, 'Classical GCP ($d=1$) allows $c(A)=1, c(B)=2$.\nBCP with $d(A, B)=2$ forbids $|1-2| < 2$!',
         fontsize=8.8, ha='center', va='center', color='#555555', style='italic',
         bbox=dict(boxstyle='square,pad=0.35', facecolor='#f8f9fa', edgecolor='#bdc3c7', linestyle=':'))

# --- Panel (b): Feasible Coloring ($K = 6$) & Constraint Verification ---
ax2 = fig.add_subplot(gs[1])
ax2.set_title(r'(b) Feasible Coloring ($K = 6$)', fontweight='bold', pad=12)
ax2.set_xlim(-0.25, 1.25)
ax2.set_ylim(-0.35, 1.25)
ax2.axis('off')

# Color assignment
colors = {'A': '#2980b9', 'B': '#27ae60', 'C': '#8e44ad', 'D': '#d35400'}
sol = {'A': 1, 'B': 3, 'C': 6, 'D': 4}

# Draw edges
for u, v, _ in edges:
    x1, y1 = pos[u]
    x2, y2 = pos[v]
    ax2.plot([x1, x2], [y1, y2], color='#888888', linewidth=1.8, linestyle='--', zorder=1)

# Draw colored nodes
for name, (x, y) in pos.items():
    c_val = sol[name]
    circle = plt.Circle((x, y), 0.12, facecolor=colors[name], edgecolor='#2c3e50', linewidth=2.0, zorder=2)
    ax2.add_patch(circle)
    ax2.text(x, y, f'{name}\n$c={c_val}$', fontsize=9.5, fontweight='bold', ha='center', va='center', color='white', zorder=3)

# Constraint verification checklist
checks = [
    r'$|c(A) - c(B)| = |1 - 3| = 2 \geq 2$  [OK]',
    r'$|c(B) - c(C)| = |3 - 6| = 3 \geq 3$  [OK]',
    r'$|c(C) - c(D)| = |6 - 4| = 2 \geq 1$  [OK]',
    r'$|c(D) - c(A)| = |4 - 1| = 3 \geq 2$  [OK]',
    r'$|c(A) - c(C)| = |1 - 6| = 5 \geq 1$  [OK]',
]
for idx, chk in enumerate(checks):
    ax2.text(0.5, -0.06 - idx*0.062, chk, fontsize=8.6, family='sans-serif', ha='center', va='center',
             color='#196f3d', fontweight='bold')

# --- Panel (c): SAT Order Encoding Ladder (1L: L_{v,i} <=> c(v) <= i) ---
ax3 = fig.add_subplot(gs[2])
ax3.set_title(r'(c) Order SAT Variables ($L_{v,i} \Leftrightarrow c(v) \leq i$)', fontweight='bold', pad=12)
ax3.set_xlim(0, 7.6)
ax3.set_ylim(-0.6, 4.8)

vertices = ['A', 'B', 'D', 'C']
vert_y = {'A': 3.7, 'B': 2.5, 'D': 1.3, 'C': 0.1}

for v in vertices:
    y = vert_y[v]
    c_val = sol[v]
    ax3.text(0.2, y, f'{v} ($c={c_val}$):', fontsize=10.0, fontweight='bold', ha='left', va='center', color=colors[v])
    
    # 6 boxes for i = 1 to 6
    for i in range(1, 7):
        val = 1 if i >= c_val else 0
        box_x = 2.0 + (i-1)*0.85
        color_box = '#d5f5e3' if val == 1 else '#fadbd8'
        border_color = '#27ae60' if val == 1 else '#e74c3c'
        rect = patches.FancyBboxPatch((box_x, y-0.35), 0.72, 0.7, boxstyle='round,pad=0.04',
                                      facecolor=color_box, edgecolor=border_color, linewidth=1.5)
        ax3.add_patch(rect)
        ax3.text(box_x+0.36, y, str(val), fontsize=10.5, fontweight='bold', ha='center', va='center',
                 color='#196f3d' if val == 1 else '#922b21')

for i in range(1, 7):
    box_x = 2.0 + (i-1)*0.85
    ax3.text(box_x+0.36, 4.5, f'$L_{{v,{i}}}$', fontsize=9.5, ha='center', va='center', color='#34495e', fontweight='bold')

ax3.text(3.8, -0.42, r'Color decoding: $\neg L_{v,i-1} \wedge L_{v,i} = \mathrm{True} \Leftrightarrow c(v) = i$',
         fontsize=8.6, ha='center', va='center', style='italic', color='#444444')

ax3.axis('off')

plt.savefig('paper/figures/bcp_illustration.pdf', bbox_inches='tight')
plt.savefig('paper/figures/bcp_illustration.png', bbox_inches='tight', dpi=300)
plt.savefig('plots/bcp_illustration.pdf', bbox_inches='tight')
plt.savefig('plots/bcp_illustration.png', bbox_inches='tight', dpi=300)
plt.close(fig)
print('Successfully generated BCP illustration figure with Feasible Coloring title!')


# =========================================================================
# FIGURE 2: Optimal Solution & Greedy Heuristic Comparison (for Heuristic section)
# =========================================================================
fig2 = plt.figure(figsize=(11.0, 4.2), dpi=300)
gs2 = fig2.add_gridspec(1, 2, width_ratios=[1.0, 1.15])

# --- Panel (a): Greedy Heuristic LDF Coloring (H = 5) ---
ax_a = fig2.add_subplot(gs2[0])
ax_a.set_title(r'(a) Greedy Degree Heuristic ($H = 5$)', fontweight='bold', pad=12)
ax_a.set_xlim(-0.25, 1.25)
ax_a.set_ylim(-0.35, 1.25)
ax_a.axis('off')

greedy_colors = {'A': '#2980b9', 'B': '#e74c3c', 'C': '#27ae60', 'D': '#f39c12'}
greedy_sol = {'A': 1, 'B': 5, 'C': 2, 'D': 3}

for u, v, _ in edges:
    x1, y1 = pos[u]
    x2, y2 = pos[v]
    ax_a.plot([x1, x2], [y1, y2], color='#888888', linewidth=1.8, linestyle='--', zorder=1)

for name, (x, y) in pos.items():
    c_val = greedy_sol[name]
    circle = plt.Circle((x, y), 0.12, facecolor=greedy_colors[name], edgecolor='#2c3e50', linewidth=2.0, zorder=2)
    ax_a.add_patch(circle)
    ax_a.text(x, y, f'{name}\n$c={c_val}$', fontsize=9.5, fontweight='bold', ha='center', va='center', color='white', zorder=3)

ax_a.text(0.5, -0.15, 'LDF Order: $\\pi = (A, C, B, D)$\nGreedy First-Fit assigns $c=(1, 5, 2, 3)$\n$\\Rightarrow$ Initial Upper Bound $H = 5$',
          fontsize=9.0, ha='center', va='center', color='#2c3e50', style='italic',
          bbox=dict(boxstyle='round,pad=0.4', facecolor='#eaf2f8', edgecolor='#2980b9', alpha=0.9))

# --- Panel (b): Provably Optimal Coloring (K* = 4 = LB) ---
ax_b = fig2.add_subplot(gs2[1])
ax_b.set_title(r'(b) Provably Optimal Coloring ($K^* = 4 = LB$)', fontweight='bold', pad=12)
ax_b.set_xlim(-0.25, 1.25)
ax_b.set_ylim(-0.35, 1.25)
ax_b.axis('off')

opt_colors = {'A': '#f39c12', 'B': '#2980b9', 'C': '#27ae60', 'D': '#2980b9'} # A: 3, B: 1, C: 4, D: 1
opt_sol = {'A': 3, 'B': 1, 'C': 4, 'D': 1}

for u, v, _ in edges:
    x1, y1 = pos[u]
    x2, y2 = pos[v]
    ax_b.plot([x1, x2], [y1, y2], color='#888888', linewidth=1.8, linestyle='--', zorder=1)

for name, (x, y) in pos.items():
    c_val = opt_sol[name]
    circle = plt.Circle((x, y), 0.12, facecolor=opt_colors[name], edgecolor='#2c3e50', linewidth=2.0, zorder=2)
    ax_b.add_patch(circle)
    ax_b.text(x, y, f'{name}\n$c^*={c_val}$', fontsize=9.5, fontweight='bold', ha='center', va='center', color='white', zorder=3)

checks_opt = [
    r'$|c^*(A) - c^*(B)| = |3 - 1| = 2 \geq 2$  [OK]',
    r'$|c^*(B) - c^*(C)| = |1 - 4| = 3 \geq 3$  [OK]',
    r'$|c^*(C) - c^*(D)| = |4 - 1| = 3 \geq 1$  [OK]',
    r'$|c^*(D) - c^*(A)| = |1 - 3| = 2 \geq 2$  [OK]',
    r'$|c^*(A) - c^*(C)| = |3 - 4| = 1 \geq 1$  [OK]',
]
for idx, chk in enumerate(checks_opt):
    ax_b.text(0.5, -0.06 - idx*0.062, chk, fontsize=8.6, family='sans-serif', ha='center', va='center',
              color='#196f3d', fontweight='bold')

plt.savefig('paper/figures/bcp_optimal_solution.pdf', bbox_inches='tight')
plt.savefig('paper/figures/bcp_optimal_solution.png', bbox_inches='tight', dpi=300)
plt.savefig('plots/bcp_optimal_solution.pdf', bbox_inches='tight')
plt.savefig('plots/bcp_optimal_solution.png', bbox_inches='tight', dpi=300)
plt.close(fig2)
print('Successfully generated BCP optimal solution figure!')
