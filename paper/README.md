# Paper & Beamer Slides: Bandwidth Coloring Problem (BCP)

This directory contains the LaTeX manuscript and presentation slides for our cross-paradigm benchmark and SAT encoding ablation study on the Bandwidth Coloring Problem (BCP).

## Files

- `main.tex`: Primary manuscript using the Elsevier `\documentclass[a4paper,fleqn]{cas-sc}` template.
- `main_article.tex`: Standalone `article` class manuscript with identical technical content for local `pdflatex` builds.
- `slides.tex`: 27-slide widescreen (`16:9`) Beamer presentation.
- `references.bib`: BibTeX bibliography (20 references).
- `figures/`: Vector PDF and high-resolution PNG figures used by the paper and slides.

## Summary of Contents

1. **Formulations (`SAT -> ILP -> CP`):**
   - SAT: Direct Assignment (`ASS-S-B`), Order Encoding (`POP-S-B`, `1L` convention), and Hybrid Order (`POPH-S-B`).
   - ILP: Direct Assignment (`ASS-I-B`) and Partial-Ordering (`POP-I-B`, `1G` convention).
   - CP & Hybrid LCG: Pure `CP` (IBM CPLEX CP Optimizer) and Boolean-reified `CP-SAT` (Google OR-Tools).
2. **SAT Encoding Ablation:**
   - Five At-Most-One (AMO) encodings on `ASS-S-B`: Pairwise, Binary, Sequential Counter, Product, and Commander.
   - Assumption-based Incremental SAT vs. Non-Incremental restarts under Descending Linear Search.
3. **Experimental Evaluation:**
   - Single-threaded (`Threads = 1`, `Timeout = 600s`) 8-solver benchmark on 33 DIMACS GEOM graphs.
   - Controlled SAT ablation across all 33 GEOM graphs.
   - Real-world cellular frequency assignment on 20 MS-CAP networks (18 US Philadelphia networks and 2 European COST 259 networks).
4. **Appendices:**
   - Appendix A: Soundness and completeness of `POP-S-B`, channeling equivalence of `POPH-S-B`, and assumption-based clause reuse.
   - Appendix B: Exact separation constraint count and LP relaxation collapse of `ASS-I-B` ($z_{\max}^{\mathrm{LP}} = 1$).
   - Appendix C: Deterministic boundary pruning rules ($i - d \le 0$, $i + d - 1 \ge K$).
   - Appendix D: Complete per-instance results across all 33 DIMACS GEOM graphs.

## Compilation

### Overleaf
Upload the contents of `paper/` (or `paper.zip` from the project root) to Overleaf and compile `main.tex` or `slides.tex` with **pdfLaTeX**.

### Local Build (`main_article.tex` / `slides.tex`)
```bash
pdflatex main_article.tex
bibtex main_article
pdflatex main_article.tex
pdflatex main_article.tex

pdflatex slides.tex
pdflatex slides.tex
```
