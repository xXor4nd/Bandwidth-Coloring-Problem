import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

# Tự động nạp site-packages từ myvenv nếu môi trường chưa kích hoạt
venv_site = ROOT_DIR / "myvenv" / "Lib" / "site-packages"
if venv_site.is_dir():
    sys.path.insert(1, str(venv_site))

import unittest

from src.encodings.ass_s_b import encode_ass_s_b, encode_pairwise
from src.encodings.pop_s_b import encode_order, encode_pop_s_b
from src.encodings.poph_s_b import encode_hybrid, encode_poph_s_b
from src.solvers.cplex_cp_solver import HAS_DOCPLEX_CP, solve_bcp_cplex_cp
from src.solvers.cplex_mip_solver import HAS_CPLEX_MIP, solve_bcp_cplex_mip
from src.solvers.gurobi_mip_solver import HAS_GUROBI, solve_bcp_gurobi_mip, solve_bcp_ilp
from src.solvers.ortools_cpsat_solver import HAS_ORTOOLS_CPSAT, solve_bcp_ortools_cpsat
from src.solvers.sat_solver import (
    solve_bcp_hybrid_sat,
    solve_bcp_incremental_hybrid_sat,
    solve_bcp_incremental_order_sat,
    solve_bcp_incremental_pairwise_sat,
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

    def test_incremental_sat_toy(self):
        solvers = [
            ("order_inc_assump", lambda g: solve_bcp_incremental_order_sat(g, use_assumptions=True)),
            ("order_inc_clause", lambda g: solve_bcp_incremental_order_sat(g, use_assumptions=False)),
            ("pairwise_inc_assump", lambda g: solve_bcp_incremental_pairwise_sat(g, use_assumptions=True)),
            ("pairwise_inc_clause", lambda g: solve_bcp_incremental_pairwise_sat(g, use_assumptions=False)),
            ("hybrid_inc", solve_bcp_incremental_hybrid_sat),
        ]

        for name, solver_fn in solvers:
            with self.subTest(solver=name):
                res = solver_fn(self.toy_graph)
                self.assertTrue(res.is_optimal)
                self.assertGreaterEqual(res.best_ub, 5)

                valid, msg = validate_coloring(self.toy_graph, res.best_solution)
                self.assertTrue(valid, f"{name}: {msg}")
                self.assertEqual(compute_span(res.best_solution), res.best_ub)

    def test_incremental_sat_geom20(self):
        solvers = [
            ("order_inc_assump", lambda g: solve_bcp_incremental_order_sat(g, use_assumptions=True, time_limit_sec=60)),
            ("order_inc_clause", lambda g: solve_bcp_incremental_order_sat(g, use_assumptions=False, time_limit_sec=60)),
            ("pairwise_inc", lambda g: solve_bcp_incremental_pairwise_sat(g, time_limit_sec=60)),
            ("hybrid_inc", lambda g: solve_bcp_incremental_hybrid_sat(g, time_limit_sec=60)),
        ]

        for name, solver_fn in solvers:
            with self.subTest(solver=name):
                res = solver_fn(self.geom20)
                self.assertTrue(res.is_optimal, f"{name} should prove optimality")
                self.assertEqual(res.best_ub, 21, f"{name} must find optimal span 21")

                valid, msg = validate_coloring(self.geom20, res.best_solution)
                self.assertTrue(valid, f"{name} coloring invalid: {msg}")

    def test_toy_graph_gurobi_mip(self):
        if not HAS_GUROBI:
            self.skipTest("gurobipy chưa được cài đặt trong môi trường này.")

        for model_type in ["ASS-I-B", "POP-I-B"]:
            with self.subTest(model_type=model_type):
                try:
                    res = solve_bcp_gurobi_mip(self.toy_graph, model_type=model_type)
                except NotImplementedError as e:
                    self.skipTest(f"{model_type} chưa được triển khai: {e}")
                self.assertTrue(res.is_optimal)
                self.assertGreaterEqual(res.best_ub, 5)
                valid, msg = validate_coloring(self.toy_graph, res.best_solution)
                self.assertTrue(valid, f"Gurobi {model_type}: {msg}")

    def test_geom20_gurobi_mip(self):
        if not HAS_GUROBI:
            self.skipTest("gurobipy chưa được cài đặt trong môi trường này.")

        for model_type in ["ASS-I-B", "POP-I-B"]:
            with self.subTest(model_type=model_type):
                try:
                    res = solve_bcp_gurobi_mip(self.geom20, model_type=model_type, time_limit_sec=60)
                except NotImplementedError as e:
                    self.skipTest(f"{model_type} chưa được triển khai: {e}")
                self.assertTrue(res.is_optimal, f"Gurobi {model_type} phải chứng minh tối ưu")
                self.assertEqual(res.best_ub, 21, f"Gurobi {model_type} phải tìm ra span tối ưu 21")
                valid, msg = validate_coloring(self.geom20, res.best_solution)
                self.assertTrue(valid, f"Gurobi {model_type} sai nghiệm: {msg}")

    def test_toy_graph_cplex_mip(self):
        if not HAS_CPLEX_MIP:
            self.skipTest("docplex.mp chưa được cài đặt trong môi trường này.")

        for model_type in ["ASS-I-B", "POP-I-B"]:
            with self.subTest(model_type=model_type):
                res = solve_bcp_cplex_mip(self.toy_graph, model_type=model_type)
                self.assertTrue(res.is_optimal)
                self.assertGreaterEqual(res.best_ub, 5)
                valid, msg = validate_coloring(self.toy_graph, res.best_solution)
                self.assertTrue(valid, f"CPLEX MIP {model_type}: {msg}")

    def test_geom20_cplex_mip(self):
        if not HAS_CPLEX_MIP:
            self.skipTest("docplex.mp chưa được cài đặt trong môi trường này.")

        for model_type in ["ASS-I-B", "POP-I-B"]:
            with self.subTest(model_type=model_type):
                res = solve_bcp_cplex_mip(self.geom20, model_type=model_type, time_limit_sec=60)
                self.assertTrue(res.is_optimal, f"CPLEX MIP {model_type} phải chứng minh tối ưu")
                self.assertEqual(res.best_ub, 21, f"CPLEX MIP {model_type} phải tìm ra span tối ưu 21")
                valid, msg = validate_coloring(self.geom20, res.best_solution)
                self.assertTrue(valid, f"CPLEX MIP {model_type} sai nghiệm: {msg}")

    def test_toy_graph_cp(self):
        cp_solvers = []
        if HAS_ORTOOLS_CPSAT:
            cp_solvers.append(("OR-Tools CP-SAT", solve_bcp_ortools_cpsat))
        if HAS_DOCPLEX_CP:
            cp_solvers.append(("CPLEX CP", solve_bcp_cplex_cp))

        for name, solver_fn in cp_solvers:
            with self.subTest(solver=name):
                res = solver_fn(self.toy_graph)
                self.assertTrue(res.is_optimal, f"{name} phải chứng minh tối ưu")
                self.assertGreaterEqual(res.best_ub, 5)
                valid, msg = validate_coloring(self.toy_graph, res.best_solution)
                self.assertTrue(valid, f"{name}: {msg}")

    def test_geom20_cp(self):
        cp_solvers = []
        if HAS_ORTOOLS_CPSAT:
            cp_solvers.append(("OR-Tools CP-SAT", solve_bcp_ortools_cpsat))
        if HAS_DOCPLEX_CP:
            cp_solvers.append(("CPLEX CP", solve_bcp_cplex_cp))

        for name, solver_fn in cp_solvers:
            with self.subTest(solver=name):
                res = solver_fn(self.geom20, time_limit_sec=60)
                self.assertTrue(res.is_optimal, f"{name} phải chứng minh tối ưu")
                self.assertEqual(res.best_ub, 21, f"{name} phải tìm ra span tối ưu 21")
                valid, msg = validate_coloring(self.geom20, res.best_solution)
                self.assertTrue(valid, f"{name} sai nghiệm: {msg}")


if __name__ == "__main__":
    unittest.main()
