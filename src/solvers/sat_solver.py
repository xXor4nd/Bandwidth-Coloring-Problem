import time
from pysat.solvers import Solver

from src.encodings.hybrid import decode_hybrid_model, encode_hybrid
from src.encodings.order import decode_order_model, encode_order
from src.encodings.pairwise import decode_pairwise_model, encode_pairwise
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring

ENCODINGS = {
    "pairwise": (encode_pairwise, decode_pairwise_model),
    "order": (encode_order, decode_order_model),
    "hybrid": (encode_hybrid, decode_hybrid_model),
}


class SolverResult:
    def __init__(
        self,
        best_ub: int,
        best_solution: dict[int, int],
        is_optimal: bool,
        runtime_sec: float,
        num_vars_init: int = 0,
        num_clauses_init: int = 0,
    ):
        self.best_ub = best_ub
        self.best_solution = best_solution
        self.is_optimal = is_optimal
        self.runtime_sec = runtime_sec
        self.num_vars_init = num_vars_init
        self.num_clauses_init = num_clauses_init

    def __repr__(self) -> str:
        return (
            f"SolverResult(best_ub={self.best_ub}, "
            f"is_optimal={self.is_optimal}, "
            f"runtime={self.runtime_sec:.4f}s)"
        )


def solve_bcp_sat(
    graph: Graph,
    encoding: str = "order",
    solver_name: str = "cadical195",
    incremental: bool = False,
    initial_ub: int | None = None,
    lb: int | None = None,
    time_limit_sec: float | None = None,
) -> SolverResult:
    if incremental:
        from src.solvers.incremental_sat_solver import solve_bcp_incremental_sat
        return solve_bcp_incremental_sat(
            graph=graph,
            encoding=encoding,
            solver_name=solver_name,
            initial_ub=initial_ub,
            lb=lb,
            time_limit_sec=time_limit_sec,
        )

    if encoding not in ENCODINGS:
        raise ValueError(f"Unknown encoding '{encoding}'. Choose from {list(ENCODINGS.keys())}")

    encode_fn, decode_fn = ENCODINGS[encoding]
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

        cnf = encode_fn(graph, current_k)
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

            coloring = decode_fn(model, graph.num_vertices, current_k)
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


def solve_bcp_pairwise_sat(graph: Graph, **kwargs) -> SolverResult:
    return solve_bcp_sat(graph, encoding="pairwise", **kwargs)


def solve_bcp_order_sat(graph: Graph, **kwargs) -> SolverResult:
    return solve_bcp_sat(graph, encoding="order", **kwargs)


def solve_bcp_hybrid_sat(graph: Graph, **kwargs) -> SolverResult:
    return solve_bcp_sat(graph, encoding="hybrid", **kwargs)


def solve_bcp_incremental_sat(graph: Graph, **kwargs) -> SolverResult:
    from src.solvers.incremental_sat_solver import solve_bcp_incremental_sat as _solve
    return _solve(graph, **kwargs)


def solve_bcp_incremental_order_sat(graph: Graph, **kwargs) -> SolverResult:
    from src.solvers.incremental_sat_solver import solve_bcp_incremental_order_sat as _solve
    return _solve(graph, **kwargs)


def solve_bcp_incremental_pairwise_sat(graph: Graph, **kwargs) -> SolverResult:
    from src.solvers.incremental_sat_solver import solve_bcp_incremental_pairwise_sat as _solve
    return _solve(graph, **kwargs)


def solve_bcp_incremental_hybrid_sat(graph: Graph, **kwargs) -> SolverResult:
    from src.solvers.incremental_sat_solver import solve_bcp_incremental_hybrid_sat as _solve
    return _solve(graph, **kwargs)

