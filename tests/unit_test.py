import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from src.encodings.hybrid import encode_hybrid
from src.encodings.order import encode_order
from src.encodings.pairwise import encode_pairwise
from src.solvers.sat_solver import (
    solve_bcp_hybrid_sat,
    solve_bcp_order_sat,
    solve_bcp_pairwise_sat,
)
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph, parse_dimacs_col
from src.utils.validator import compute_span, validate_coloring


class TestBcpUnit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geom20 = parse_dimacs_col("data/GEOM20.col")
        cls.lb_geom20 = compute_lb(cls.geom20)

        # Toy triangle with edge weights: (1, 2, d=2), (2, 3, d=3), (1, 3, d=4)
        edges = [(1, 2, 2), (2, 3, 3), (1, 3, 4)]
        adj = {1: [(2, 2), (3, 4)], 2: [(1, 2), (3, 3)], 3: [(1, 4), (2, 3)]}
        cls.toy_graph = Graph(num_vertices=3, edges=edges, adj=adj)

    def test_parser_and_bounds(self):
        self.assertEqual(self.geom20.num_vertices, 20)
        self.assertEqual(len(self.geom20.edges), 20)
        self.assertEqual(self.lb_geom20, 10)
        self.assertEqual(compute_simple_ub(self.geom20), 180)

        self.assertEqual(compute_lb(self.toy_graph), 5)
        self.assertEqual(compute_simple_ub(self.toy_graph), 12)

    def test_cnf_variable_counts_toy(self):
        k = 4
        edges = [(1, 2, 2)]
        adj = {1: [(2, 2)], 2: [(1, 2)]}
        g = Graph(num_vertices=2, edges=edges, adj=adj)

        cnf_pairwise = encode_pairwise(g, k)
        self.assertEqual(cnf_pairwise.nv, 2 * 4)  # n * K = 8

        cnf_order = encode_order(g, k)
        self.assertEqual(cnf_order.nv, 2 * 3)  # n * (K - 1) = 6

        cnf_hybrid = encode_hybrid(g, k)
        self.assertEqual(cnf_hybrid.nv, 2 * 4 + 2 * 3)  # n * K + n * (K - 1) = 14

    def test_toy_graph_solvers(self):
        solvers = [
            ("pairwise", solve_bcp_pairwise_sat),
            ("order", solve_bcp_order_sat),
            ("hybrid", solve_bcp_hybrid_sat),
        ]

        for name, solver_fn in solvers:
            with self.subTest(encoding=name):
                res = solver_fn(self.toy_graph)
                self.assertTrue(res.is_optimal)
                self.assertGreaterEqual(res.best_ub, 5)

                valid, msg = validate_coloring(self.toy_graph, res.best_solution)
                self.assertTrue(valid, f"{name}: {msg}")
                self.assertEqual(compute_span(res.best_solution), res.best_ub)

    def test_geom20_all_encodings(self):
        solvers = [
            ("pairwise", solve_bcp_pairwise_sat),
            ("order", solve_bcp_order_sat),
            ("hybrid", solve_bcp_hybrid_sat),
        ]

        for name, solver_fn in solvers:
            with self.subTest(encoding=name):
                res = solver_fn(self.geom20, solver_name="cadical195", time_limit_sec=60)
                self.assertTrue(res.is_optimal, f"{name} should prove optimality")
                self.assertEqual(res.best_ub, 21, f"{name} must find optimal span 21")

                valid, msg = validate_coloring(self.geom20, res.best_solution)
                self.assertTrue(valid, f"{name} coloring invalid: {msg}")


if __name__ == "__main__":
    unittest.main()
