import time
from pysat.solvers import Solver

from src.encodings.ass_s_b import decode_ass_s_b_model, encode_ass_s_b, var_id as var_id_pairwise
from src.encodings.pop_s_b import decode_pop_s_b_model, encode_pop_s_b, var_l as var_l_order
from src.encodings.poph_s_b import decode_poph_s_b_model, encode_poph_s_b, var_l as var_l_hybrid
from src.solvers.sat_solver import SolverResult
from src.utils.bounds import compute_lb, greedy_degree_bcp
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring

SUPPORTED_ENCODINGS = (
    "order", "pop_s_b", "pop-s-b",
    "pairwise", "ass_s_b", "ass-s-b",
    "hybrid", "poph_s_b", "poph-s-b",
)


def solve_bcp_incremental_sat(
    graph: Graph,
    encoding: str = "order",
    solver_name: str = "cadical195",
    initial_ub: int | None = None,
    lb: int | None = None,
    time_limit_sec: float | None = None,
) -> SolverResult:
    """
    Incremental SAT solver for BCP using solver assumptions:
    builds CNF once at K_init = H and tightens the span from H - 1 down to LB
    via solver.solve(assumptions=...), preserving learned CDCL clauses across steps.
    """
    if encoding not in SUPPORTED_ENCODINGS:
        raise ValueError(f"Unknown encoding '{encoding}'. Choose from {SUPPORTED_ENCODINGS}")

    start_time = time.perf_counter()

    lower_bound = compute_lb(graph) if lb is None else lb
    if initial_ub is None:
        upper_bound, best_solution = greedy_degree_bcp(graph)
    else:
        upper_bound = initial_ub
        best_solution = {}

    k_init = upper_bound
    enc_norm = encoding.lower()
    if enc_norm in ("order", "pop_s_b", "pop-s-b"):
        cnf = encode_pop_s_b(graph, k_init)
        decode_fn = decode_pop_s_b_model
    elif enc_norm in ("pairwise", "ass_s_b", "ass-s-b"):
        cnf = encode_ass_s_b(graph, k_init)
        decode_fn = decode_ass_s_b_model
    else:
        cnf = encode_poph_s_b(graph, k_init)
        decode_fn = decode_poph_s_b_model

    init_vars = cnf.nv
    init_clauses = len(cnf.clauses)

    solver = Solver(name=solver_name, bootstrap_with=cnf)

    current_k = upper_bound - 1
    best_ub = upper_bound
    is_optimal = upper_bound <= lower_bound
    n = graph.num_vertices

    while current_k >= lower_bound:
        if time_limit_sec and (time.perf_counter() - start_time) >= time_limit_sec:
            break

        if enc_norm in ("order", "pop_s_b", "pop-s-b"):
            lits_to_clamp = [var_l_order(u, current_k, k_init) for u in range(1, n + 1)]
        elif enc_norm in ("hybrid", "poph_s_b", "poph-s-b"):
            lits_to_clamp = [var_l_hybrid(u, current_k, n, k_init) for u in range(1, n + 1)]
        else:
            lits_to_clamp = [
                -var_id_pairwise(u, j, k_init)
                for u in range(1, n + 1)
                for j in range(current_k + 1, k_init + 1)
            ]

        is_sat = solver.solve(assumptions=lits_to_clamp)

        if is_sat:
            model = solver.get_model()
            assert model is not None, "SAT solver returned SAT but model is None"

            coloring = decode_fn(model, n, k_init)
            valid, msg = validate_coloring(graph, coloring)
            if not valid:
                solver.delete()
                raise RuntimeError(f"Incremental SAT produced invalid coloring: {msg}")

            actual_span = compute_span(coloring)
            best_solution = coloring
            best_ub = actual_span

            if actual_span <= lower_bound:
                is_optimal = True
                break

            current_k = actual_span - 1
        else:
            if best_solution:
                is_optimal = True
            break

    solver.delete()
    elapsed = time.perf_counter() - start_time

    return SolverResult(
        best_ub=best_ub,
        best_solution=best_solution,
        is_optimal=is_optimal,
        runtime_sec=elapsed,
        num_vars_init=init_vars,
        num_clauses_init=init_clauses,
    )


def solve_bcp_incremental_order_sat(graph: Graph, **kwargs) -> SolverResult:
    return solve_bcp_incremental_sat(graph, encoding="order", **kwargs)


def solve_bcp_incremental_pairwise_sat(graph: Graph, **kwargs) -> SolverResult:
    return solve_bcp_incremental_sat(graph, encoding="pairwise", **kwargs)


def solve_bcp_incremental_hybrid_sat(graph: Graph, **kwargs) -> SolverResult:
    return solve_bcp_incremental_sat(graph, encoding="hybrid", **kwargs)

