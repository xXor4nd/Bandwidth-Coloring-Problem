import unittest

from src.encodings.pairwise import encode_pairwise
from src.solvers.sat_solver import solve_bcp_pairwise_sat
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph, parse_dimacs_col
from src.utils.validator import compute_span, validate_coloring


class TestPairwiseSat(unittest.TestCase):
    def test_bounds_and_toy_graph(self):
        edges = [(1, 2, 2), (2, 3, 3), (1, 3, 4)]
        adj = {1: [(2, 2), (3, 4)], 2: [(1, 2), (3, 3)], 3: [(1, 4), (2, 3)]}
        graph = Graph(num_vertices=3, edges=edges, adj=adj)

        lb = compute_lb(graph)
        self.assertEqual(lb, 5)

        ub = compute_simple_ub(graph)
        self.assertEqual(ub, 12)

        result = solve_bcp_pairwise_sat(graph)
        self.assertTrue(result.is_optimal)
        self.assertGreaterEqual(result.best_ub, lb)

        valid, msg = validate_coloring(graph, result.best_solution)
        self.assertTrue(valid, msg)
        self.assertEqual(compute_span(result.best_solution), result.best_ub)

    def test_cnf_sizes_toy_graph(self):
        edges = [(1, 2, 2)]
        adj = {1: [(2, 2)], 2: [(1, 2)]}
        graph = Graph(num_vertices=2, edges=edges, adj=adj)
        k = 4

        cnf = encode_pairwise(graph, k)
        self.assertEqual(len(cnf.clauses), 24)
        self.assertEqual(cnf.nv, 2 * 4)

    def test_geom20_file_parser_and_bounds(self):
        graph = parse_dimacs_col("data/GEOM20.col")
        self.assertEqual(graph.num_vertices, 20)
        self.assertEqual(len(graph.edges), 20)

        lb = compute_lb(graph)
        self.assertEqual(lb, 10)

        ub = compute_simple_ub(graph)
        self.assertEqual(ub, 180)

    def test_geom20_solve_pairwise(self):
        graph = parse_dimacs_col("data/GEOM20.col")
        lb = compute_lb(graph)

        result = solve_bcp_pairwise_sat(graph, solver_name="cadical195", time_limit_sec=60)
        self.assertTrue(bool(result.best_solution))

        valid, msg = validate_coloring(graph, result.best_solution)
        self.assertTrue(valid, msg)
        self.assertGreaterEqual(result.best_ub, lb)


if __name__ == "__main__":
    unittest.main()
