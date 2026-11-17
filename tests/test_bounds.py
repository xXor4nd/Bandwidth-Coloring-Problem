import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

venv_site = ROOT_DIR / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

import unittest
from src.utils.bounds import (
    compute_greedy_ub,
    compute_lb,
    compute_simple_ub,
    compute_ub,
    greedy_degree_bcp,
)
from src.utils.graph_parser import Graph, parse_dimacs_col
from src.utils.validator import validate_coloring


class TestBounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geom20 = parse_dimacs_col("data/GEOM20.col")

        edges = [(1, 2, 2), (2, 3, 3), (1, 3, 4)]
        adj = {1: [(2, 2), (3, 4)], 2: [(1, 2), (3, 3)], 3: [(1, 4), (2, 3)]}
        cls.toy_graph = Graph(num_vertices=3, edges=edges, adj=adj)

    def test_lower_bound(self):
        self.assertEqual(compute_lb(self.geom20), 10)
        self.assertEqual(compute_lb(self.toy_graph), 5)

    def test_greedy_degree_toy(self):
        span, coloring = greedy_degree_bcp(self.toy_graph)
        self.assertGreaterEqual(span, 5)
        self.assertLessEqual(span, compute_simple_ub(self.toy_graph))
        valid, msg = validate_coloring(self.toy_graph, coloring)
        self.assertTrue(valid, f"Greedy toy invalid: {msg}")

    def test_greedy_degree_geom20(self):
        span, coloring = greedy_degree_bcp(self.geom20)
        # Optimal is 21, greedy degree should get very close (e.g. 22 <= span <= 25)
        self.assertGreaterEqual(span, 10)
        self.assertLessEqual(span, 25)
        self.assertLess(span, compute_simple_ub(self.geom20))  # far better than 180

        valid, msg = validate_coloring(self.geom20, coloring)
        self.assertTrue(valid, f"Greedy geom20 invalid: {msg}")

        # Test wrapper functions
        self.assertEqual(compute_greedy_ub(self.geom20), span)
        self.assertEqual(compute_ub(self.geom20), span)


if __name__ == "__main__":
    unittest.main()

