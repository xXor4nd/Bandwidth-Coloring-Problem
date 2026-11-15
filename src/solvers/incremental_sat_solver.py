import time
from pysat.solvers import Solver

from src.encodings.hybrid import decode_hybrid_model, encode_hybrid, var_l as var_l_hybrid
from src.encodings.order import decode_order_model, encode_order, var_l as var_l_order
from src.encodings.pairwise import decode_pairwise_model, encode_pairwise, var_id as var_id_pairwise
from src.solvers.sat_solver import SolverResult
from src.utils.bounds import compute_lb, compute_simple_ub
from src.utils.graph_parser import Graph
from src.utils.validator import compute_span, validate_coloring

SUPPORTED_ENCODINGS = ("order", "pairwise", "hybrid")


def solve_bcp_incremental_sat(
    graph: Graph,
    encoding: str = "order",
    solver_name: str = "cadical195",
    use_assumptions: bool = True,
    initial_ub: int | None = None,
    lb: int | None = None,
    time_limit_sec: float | None = None,
) -> SolverResult:
    """
    Giai bai toan BCP bang Incremental SAT (Bo giai gia tang):
    - Khoi tao duy nhat mot phien ban SAT solver voi CNF o nguong tren K_init = H.
    - Giu nguyen solver va toan bo tap menh de hoc duoc (learned clauses) qua cac vong lap.
    - O moi buoc ha nguong K (tu H-1 xuong LB), siet can mau bang:
      + Assumptions (mac dinh): truyen cac literal gia dinh vao solver.solve(assumptions=...)
      + Unit clauses: them vinh vien menh de don vi vao solver.add_clause([...])
    """
    if encoding not in SUPPORTED_ENCODINGS:
        raise ValueError(f"Unknown encoding '{encoding}'. Choose from {SUPPORTED_ENCODINGS}")

    start_time = time.perf_counter()

    lower_bound = compute_lb(graph) if lb is None else lb
    upper_bound = compute_simple_ub(graph) if initial_ub is None else initial_ub
    k_init = upper_bound

    # 1. Khoi tao CNF tai nguong can tren k_init = H
    if encoding == "order":
        cnf = encode_order(graph, k_init)
        decode_fn = decode_order_model
    elif encoding == "pairwise":
        cnf = encode_pairwise(graph, k_init)
        decode_fn = decode_pairwise_model
    else:  # hybrid
        cnf = encode_hybrid(graph, k_init)
        decode_fn = decode_hybrid_model

    init_vars = cnf.nv
    init_clauses = len(cnf.clauses)

    solver = Solver(name=solver_name, bootstrap_with=cnf)

    current_k = upper_bound - 1
    best_solution: dict[int, int] = {}
    best_ub = upper_bound
    is_optimal = False
    last_clamped_k = k_init
    n = graph.num_vertices

    # 2. Vong lap giam dan nguong mau (Descending Linear Search)
    while current_k >= lower_bound:
        if time_limit_sec and (time.perf_counter() - start_time) >= time_limit_sec:
            break

        # Tao danh sach cac literal de khoa mau > current_k
        if encoding == "order":
            # Khoa bien bac thang L_{u, current_k} = True (c(u) <= current_k)
            lits_to_clamp = [var_l_order(u, current_k, k_init) for u in range(1, n + 1)]
        elif encoding == "hybrid":
            # Khoa bien bac thang L_{u, current_k} = True trong mo hinh lai
            lits_to_clamp = [var_l_hybrid(u, current_k, n, k_init) for u in range(1, n + 1)]
        else:  # pairwise
            # Cam tat ca cac mau j nam trong khoang (current_k, k_init]
            if use_assumptions:
                lits_to_clamp = [
                    -var_id_pairwise(u, j, k_init)
                    for u in range(1, n + 1)
                    for j in range(current_k + 1, k_init + 1)
                ]
            else:
                # O che do add_clause, chi can cam cac mau moi tu current_k + 1 den last_clamped_k
                lits_to_clamp = [
                    -var_id_pairwise(u, j, k_init)
                    for u in range(1, n + 1)
                    for j in range(current_k + 1, last_clamped_k + 1)
                ]

        # 3. Goi solver voi assumptions hoac bo sung unit clauses
        if use_assumptions:
            is_sat = solver.solve(assumptions=lits_to_clamp)
        else:
            for lit in lits_to_clamp:
                solver.add_clause([lit])
            is_sat = solver.solve()
            last_clamped_k = current_k

        # 4. Xu ly ket qua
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

            # Neu dat toi can duoi LB thi da toi uu tuyet doi
            if actual_span <= lower_bound:
                is_optimal = True
                break

            # Nhay buoc xuong duoi span thuc te dat duoc
            current_k = actual_span - 1
        else:
            # Khi khong con tim duoc loi giai o current_k, nghiem truoc do la toi uu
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

