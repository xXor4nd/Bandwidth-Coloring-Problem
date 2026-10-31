import time
from typing import NamedTuple
from pysat.solvers import Solver

from src.encodings.pairwise import decode_pairwise_model, encode_pairwise
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring


class SolverResult(NamedTuple):
    best_ub: int
    best_solution: dict[int, int]
    is_optimal: bool
    runtime_sec: float
    num_vars_init: int
    num_clauses_init: int


def solve_bcp_pairwise_sat(
    graph: Graph,
    solver_name: str = "cadical195",
    initial_ub: int | None = None,
    lb: int | None = None,
    time_limit_sec: float | None = None,
) -> SolverResult:
    start_time = time.perf_counter()

    lower_bound = compute_lb(graph) if lb is None else lb
    upper_bound = compute_simple_ub(graph) if initial_ub is None else initial_ub

    current_k = upper_bound - 1
    best_solution: dict[int, int] = {}
    best_ub = upper_bound
    is_optimal = False

    init_vars = 0
    init_clauses = 0
    first_step = True

    while current_k >= lower_bound:
        if time_limit_sec and (time.perf_counter() - start_time) >= time_limit_sec:
            break

        cnf = encode_pairwise(graph, current_k)
        if first_step:
            init_vars = cnf.nv
            init_clauses = len(cnf.clauses)
            first_step = False

        solver = Solver(name=solver_name, bootstrap_with=cnf)
        is_sat = solver.solve()

        if is_sat:
            model = solver.get_model()
            solver.delete()
            assert model is not None, "SAT solver returned SAT but model is None"

            coloring = decode_pairwise_model(model, graph.num_vertices, current_k)
            valid, msg = validate_coloring(graph, coloring)
            if not valid:
                raise RuntimeError(f"Internal error: solver produced invalid coloring: {msg}")

            actual_span = compute_span(coloring)
            best_solution = coloring
            best_ub = actual_span

            if actual_span <= lower_bound:
                is_optimal = True
                break

            current_k = actual_span - 1
        else:
            solver.delete()
            # If current_k was UNSAT and we already have a feasible solution, best_ub is optimal
            if best_solution:
                is_optimal = True
            break

    elapsed = time.perf_counter() - start_time
    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=init_vars,
        num_clauses_init=init_clauses,
    )
