import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.applications.frequency_assignment import load_fap_network, solve_fap
from src.utils.validator import validate_coloring


class TestFrequencyAssignment(unittest.TestCase):
    def test_solve_c21_instance(self):
        file_path = ROOT_DIR / "data" / "c21_1_d1.col"
        if not file_path.is_file():
            self.skipTest("File c21_1_d1.col không tồn tại.")

        name, graph = load_fap_network(file_path)
        self.assertEqual(name, "c21_1_d1")
        self.assertEqual(graph.num_vertices, 21)

        res = solve_fap(graph, network_name=name, solver="pop_s_b")
        self.assertTrue(res.is_optimal)
        self.assertTrue(res.is_interference_free)
        self.assertLessEqual(res.spectrum_span, 8)
        self.assertEqual(len(res.channel_assignment), 21)

        valid, msg = validate_coloring(graph, res.channel_assignment)
        self.assertTrue(valid, f"Nghiệm FAP vi phạm can nhiễu: {msg}")

    def test_solve_c55_instance(self):
        file_path = ROOT_DIR / "data" / "c55_1_d1.col"
        if not file_path.is_file():
            self.skipTest("File c55_1_d1.col không tồn tại.")

        name, graph = load_fap_network(file_path)
        self.assertEqual(name, "c55_1_d1")
        self.assertEqual(graph.num_vertices, 55)

        res = solve_fap(graph, network_name=name, solver="pop_s_b")
        self.assertTrue(res.is_optimal)
        self.assertTrue(res.is_interference_free)
        self.assertLessEqual(res.spectrum_span, 8)

        valid, msg = validate_coloring(graph, res.channel_assignment)
        self.assertTrue(valid, f"Nghiệm FAP c55 vi phạm can nhiễu: {msg}")

    def test_solve_c25_tight_greedy_instance(self):
        file_path = ROOT_DIR / "data" / "c25_1_d3.col"
        if not file_path.is_file():
            self.skipTest("File c25_1_d3.col không tồn tại.")

        name, graph = load_fap_network(file_path)
        res = solve_fap(graph, network_name=name, solver="pop_s_b")
        self.assertTrue(res.is_optimal)
        self.assertTrue(res.is_interference_free)
        self.assertEqual(res.spectrum_span, 8)


if __name__ == "__main__":
    unittest.main()

