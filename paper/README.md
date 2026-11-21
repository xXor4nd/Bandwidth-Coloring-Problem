# Academic Report / Paper: Bandwidth Coloring Problem (BCP)

This directory contains the publication-grade scientific paper formatted according to the guidelines of the course **Các vấn đề hiện đại KHMT** and modeled after top research papers in the field:
1. **Faber, Jabrayilov, Mutzel (SAT 2024 / LIPIcs)**: *SAT Encoding of Partial Ordering Models for Graph Coloring Problems*.
2. **Nguyen, Kieu, To (arXiv 2026)**: *SAT Encodings for Bandwidth Coloring: A Systematic Design Study*.

---

## Directory Structure

```
paper/
├── main.tex             # Primary paper using Elsevier \documentclass[a4paper,fleqn]{cas-sc}
├── main_article.tex     # Standalone standard article class for 1-click local compilation
├── references.bib       # Complete BibTeX bibliography (15 citations)
├── README.md            # Compilation instructions and documentation
└── figures/             # High-resolution vector PDF & PNG plots generated via cnsplots
    ├── cactus_plot.pdf
    ├── runtime_comparison.pdf
    ├── clause_scaling.pdf
    ├── multipanel_figure.pdf
    ├── ablation_amo_clauses.pdf
    ├── ablation_incremental.pdf
    ├── ablation_amo_variables.pdf
    ├── ablation_multipanel.pdf
    ├── mscap_spectrum_saving.pdf
    └── mscap_channel_allocation.pdf
```

---

## Paper Content & Academic Structure

1. **Title & Abstract:**
   - Formal definition of the Bandwidth Coloring Problem (BCP) and span minimization $K^* = \min \max c(v)$.
   - Real-world motivation: Frequency Assignment Problem (FAP / MS-CAP) under electromagnetic interference.
2. **Mathematical Formulations across 3 Paradigms:**
   - **Integer Linear Programming (ILP):** Direct Assignment (\texttt{ASS-I-B}) with $O(H \cdot |E| \cdot \bar{d})$ constraints vs. Partial Ordering (\texttt{POP-I-B}) with $O(H \cdot |E|)$ constraints.
   - **Constraint Programming (CP & CP-SAT):** Absolute difference interval constraints and Google OR-Tools Boolean reification.
   - **SAT Encodings:** Direct Assignment (\texttt{ASS-S-B}) with ALO/AMO vs. Order Encodings (\texttt{POP-S-B}, \texttt{POPH-S-B}) under the $1L$ ($\le$) convention.
3. **Algorithmic Innovations & SAT Ablation:**
   - 5 At-Most-One (AMO) architectures: Pairwise, Bitwise, Sequential Counter (Sinz), Product (Chen), and Commander (Klieber).
   - Incremental SAT with CDCL Assumption-based Clamping vs Unit Clauses vs Non-incremental restarts.
4. **Computational Experiments & Empirical Findings:**
   - Unified Cross-Paradigm Benchmark on 33 DIMACS GEOM instances (Timeout = 600.0s, Threads = 1).
   - Supremacy of Order-based SAT (27/33 solved, avg 6.57s) and CP-SAT (26/33, avg 10.55s).
   - Collapse of ILP branch-and-bound due to weak LP relaxations.
   - SAT Ablation: Commander AMO encoding cuts clauses by $48.2\%$ and doubles speed; Incremental assumptions deliver a nearly $4\times$ speedup.
   - MS-CAP real-world cellular evaluation: sub-20ms solving, saving 12.5% to 18.2% spectrum span over greedy degree heuristic.
5. **Appendices (Theoretical & Rigorous):**
   - **Appendix A:** Full mathematical proof of Soundness and Completeness for Order-based SAT.
   - **Appendix B:** Exact analytical derivation of $O(H \cdot |E| \cdot \bar{d})$ vs $O(H \cdot |E|)$ constraint complexity.
   - **Appendix C:** Exact logical boundary condition reductions ($i - d \le 0$, $i + d - 1 \ge K$).
   - **Appendix D:** Complete per-instance numerical benchmark table across all 33 GEOM instances.

---

## How to Compile

### Option 1: On Overleaf (Recommended for Elsevier `cas-sc`)
1. Create a new blank project on [Overleaf](https://www.overleaf.com/).
2. Upload all files from this `paper/` folder (including the `figures/` folder).
3. Ensure `main.tex` is selected as the main document and compiler is set to **pdfLaTeX**.
4. Click **Recompile**.

### Option 2: Local Compilation (Standard `article`)
If you don't have the Elsevier CAS package installed in your local TeX distribution:
```bash
pdflatex main_article.tex
bibtex main_article
pdflatex main_article.tex
pdflatex main_article.tex
```

