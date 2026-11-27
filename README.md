# Bandwidth Coloring Problem (BCP): Cross-Paradigm Benchmark & SAT Ablation

Exact solvers, encodings, benchmark suite, paper, and presentation slides for the **Bandwidth Coloring Problem (BCP)** and cellular **Frequency Assignment Problem (MS-CAP)**.

Given an undirected graph $G = (V, E)$ with positive integer edge separation weights $d(u, v) \in \mathbb{N}^+$, the BCP finds a coloring $c: V \to \{1, \dots, K\}$ that minimizes the span $K^* = \min \max_{v \in V} c(v)$ subject to $|c(u) - c(v)| \ge d(u, v)$ for every $\{u, v\} \in E$.

## Repository Structure

```
├── src/
│   ├── encodings/       # CNF & MIP builders: POP-S-B (1L), POPH-S-B, ASS-S-B (5 AMO), ASS-I-B, POP-I-B (1G)
│   ├── solvers/         # CaDiCaL (incremental & non-incremental), OR-Tools CP-SAT, CPLEX CP, Gurobi & CPLEX MIP
│   ├── applications/    # Cellular Frequency Assignment (MS-CAP) solver & CLI
│   └── utils/           # DIMACS parser, LB / Greedy LDF bounds, independent coloring validator
├── scripts/             # Automated benchmark runner & figure generation scripts
├── data/                # 33 DIMACS GEOM graphs + 20 MS-CAP cellular networks (Philadelphia & COST 259)
├── results/             # Experimental CSV logs (cross-paradigm GEOM, SAT ablation, MS-CAP)
├── tests/               # Unit tests across bounds, encodings, AMO truth tables, solvers, and FAP
└── paper/               # LaTeX paper (Elsevier cas-sc & standalone article), Beamer slides, and figures
```

## Quick Start

```powershell
# Run the test suite
.\myvenv\Scripts\python.exe -m unittest discover -s tests -p "*.py" -v

# Solve a real-world cellular network (MS-CAP)
.\myvenv\Scripts\python.exe src/applications/frequency_assignment.py --instance data/c21_1_d1.col

# Run benchmarks (cross, ablation-sat, or fast)
.\myvenv\Scripts\python.exe scripts/run_benchmarks.py --suite fast --timeout 60
```

## Paper & Slides

- `paper/main.tex`: Main paper formatted with the Elsevier `cas-sc` class.
- `paper/main_article.tex`: Standalone `article` version for standard local `pdflatex` setups.
- `paper/slides.tex`: 27-slide widescreen Beamer presentation (`16:9`, Boadilla theme).
- `paper/references.bib`: BibTeX bibliography (20 references).
