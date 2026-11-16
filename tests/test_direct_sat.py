import itertools
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

venv_site = ROOT_DIR / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

import unittest
from pysat.solvers import Solver

from src.encodings.ass_s_b import (
    _amo_binary as encode_amo_binary,
    _amo_commander as encode_amo_commander,
    _amo_pairwise as encode_amo_pairwise,
    _amo_product as encode_amo_product,
    _amo_seqcounter as encode_amo_seqcounter,
    encode_amo,
    encode_ass_s_b_binary as encode_direct_binary,
    encode_ass_s_b_commander as encode_direct_commander,
    encode_ass_s_b_product as encode_direct_product,
    encode_ass_s_b_seqcounter as encode_direct_seqcounter,
    encode_ass_s_b as encode_pairwise,
)
from src.solvers.sat_solver import (
    solve_bcp_binary_sat,
    solve_bcp_commander_sat,
    solve_bcp_pairwise_sat,
    solve_bcp_product_sat,
    solve_bcp_seqcounter_sat,
)
from src.utils.bounds import compute_lb
from src.utils.graph_parser import Graph, parse_dimacs_col
from src.utils.validator import compute_span, validate_coloring


class TestDirectSatAmo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geom20 = parse_dimacs_col("data/GEOM20.col")
        cls.lb_geom20 = compute_lb(cls.geom20)

        # Toy triangle with edge weights: (1, 2, d=2), (2, 3, d=3), (1, 3, d=4)
        edges = [(1, 2, 2), (2, 3, 3), (1, 3, 4)]
        adj = {1: [(2, 2), (3, 4)], 2: [(1, 2), (3, 3)], 3: [(1, 4), (2, 3)]}
        cls.toy_graph = Graph(num_vertices=3, edges=edges, adj=adj)

    def test_pure_amo_truth_tables(self):
        """Kiem tra toan bo bang chan tri 2^N cua cac phuong phap AMO voi N nho."""
        amo_methods = [
            ("pairwise", encode_amo_pairwise),
            ("binary", encode_amo_binary),
            ("seqcounter", encode_amo_seqcounter),
            ("product", encode_amo_product),
            ("commander", encode_amo_commander),
        ]

        for name, fn in amo_methods:
            with self.subTest(amo_method=name):
                for n in [2, 3, 4, 5, 7]:
                    lits = list(range(1, n + 1))
                    cnf, _ = fn(lits, top_id=n)

                    for p in itertools.product([False, True], repeat=n):
                        true_count = sum(p)
                        assumps = [lits[i] if p[i] else -lits[i] for i in range(n)]

                        solver = Solver(name="cadical195", bootstrap_with=cnf)
                        is_sat = solver.solve(assumptions=assumps)
                        solver.delete()

                        if true_count <= 1:
                            self.assertTrue(
                                is_sat,
                                f"{name} fail at n={n}, assign={p}: <=1 True must be SAT",
                            )
                        else:
                            self.assertFalse(
                                is_sat,
                                f"{name} fail at n={n}, assign={p}: >1 True must be UNSAT",
                            )

    def test_amo_dispatching(self):
        """Kiem tra ham dieu phoi encode_amo."""
        lits = [1, 2, 3, 4, 5]
        for amo_type in ["pairwise", "binary", "bitwise", "seqcounter", "product", "commander"]:
            cnf, top = encode_amo(lits, amo_type=amo_type, top_id=5)
            self.assertGreater(len(cnf.clauses), 0)
            self.assertGreaterEqual(top, 5)

    def test_toy_graph_all_amo_variants(self):
        """Kiem tra giai toy graph bang ca 5 bien the AMO cua mo hinh Direct."""
        solvers = [
            ("pairwise", solve_bcp_pairwise_sat),
            ("binary", solve_bcp_binary_sat),
            ("seqcounter", solve_bcp_seqcounter_sat),
            ("product", solve_bcp_product_sat),
            ("commander", solve_bcp_commander_sat),
        ]

        for name, solver_fn in solvers:
            with self.subTest(solver=name):
                res = solver_fn(self.toy_graph)
                self.assertTrue(res.is_optimal, f"{name} must prove optimality")
                self.assertGreaterEqual(res.best_ub, 5)

                valid, msg = validate_coloring(self.toy_graph, res.best_solution)
                self.assertTrue(valid, f"{name}: {msg}")
                self.assertEqual(compute_span(res.best_solution), res.best_ub)

    def test_geom20_all_amo_variants(self):
        """Kiem tra ca 4 bien the AMO moi tren GEOM20 tim ra span 21."""
        solvers = [
            ("binary", solve_bcp_binary_sat),
            ("seqcounter", solve_bcp_seqcounter_sat),
            ("product", solve_bcp_product_sat),
            ("commander", solve_bcp_commander_sat),
        ]

        for name, solver_fn in solvers:
            with self.subTest(solver=name):
                res = solver_fn(self.geom20, time_limit_sec=60)
                self.assertTrue(res.is_optimal, f"{name} must prove optimality")
                self.assertEqual(res.best_ub, 21, f"{name} must find optimal span 21")

                valid, msg = validate_coloring(self.geom20, res.best_solution)
                self.assertTrue(valid, f"{name}: {msg}")


if __name__ == "__main__":
    unittest.main()
