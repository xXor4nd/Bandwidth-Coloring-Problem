"""
MÔ HÌNH ASS-S-B: ASSIGNMENT / DIRECT SAT ENCODING CHO BÀI TOÁN BCP

Mô hình toán học:
1. Biến quyết định:
   x_{u, i} in {0, 1} với u in V, i in {1, ..., K} (x_{u, i} = 1 <=> c(u) = i).

2. Ràng buộc:
   - ALO (At-Least-One): Mỗi đỉnh nhận ít nhất 1 màu:
     \\/_i x_{u, i} với mọi u in V.
   - AMO (At-Most-One): Mỗi đỉnh nhận nhiều nhất 1 màu.
     Hỗ trợ 5 kỹ thuật:
       + pairwise: O(N^2) mệnh đề, không biến phụ.
       + binary / bitwise: O(N log N) mệnh đề, ceil(log2 N) biến phụ (PySAT CardEnc bitwise).
       + seqcounter: O(N) mệnh đề, O(N) biến phụ (PySAT CardEnc seqcounter).
       + product: O(N) mệnh đề, 2*sqrt(N) biến phụ (Chen, 2010).
       + commander: O(N) mệnh đề, O(N/3) biến phụ (Klieber & Kwon, 2007).
   - Separation (Phân tách): |c(u) - c(v)| >= d với mọi {u, v} in E:
     (-x_{u, i} v -x_{v, j}) với |i - j| < d.
"""

import math
from pysat.card import CardEnc, EncType
from pysat.formula import CNF
from src.utils.graph_parser import Graph


def var_id(u: int, color: int, K: int) -> int:
    """Định danh biến SAT cho mệnh đề x_{u, color}."""
    return (u - 1) * K + color

def _amo_pairwise(lits: list[int], top_id: int) -> tuple[CNF, int]:
    cnf = CNF()
    m = len(lits)
    for i in range(m):
        for j in range(i + 1, m):
            cnf.append([-lits[i], -lits[j]])
    return cnf, top_id


def _amo_binary(lits: list[int], top_id: int) -> tuple[CNF, int]:
    m = len(lits)
    if m <= 1:
        return CNF(), top_id
    if m == 2:
        return _amo_pairwise(lits, top_id)
    cnf = CardEnc.atmost(lits, bound=1, encoding=EncType.bitwise, top_id=top_id)
    return cnf, max(cnf.nv, top_id)


def _amo_seqcounter(lits: list[int], top_id: int) -> tuple[CNF, int]:
    m = len(lits)
    if m <= 1:
        return CNF(), top_id
    if m == 2:
        return _amo_pairwise(lits, top_id)
    cnf = CardEnc.atmost(lits, bound=1, encoding=EncType.seqcounter, top_id=top_id)
    return cnf, max(cnf.nv, top_id)


def _amo_product(lits: list[int], top_id: int) -> tuple[CNF, int]:
    cnf = CNF()
    m = len(lits)
    if m <= 1:
        return cnf, top_id
    if m <= 3:
        return _amo_pairwise(lits, top_id)

    p = math.isqrt(m)
    if p * p < m:
        p += 1
    q = (m + p - 1) // p

    curr = top_id
    rows = [curr + i for i in range(1, p + 1)]
    curr += p
    cols = [curr + j for j in range(1, q + 1)]
    curr += q

    for k, lit in enumerate(lits):
        r = k // q
        c = k % q
        cnf.append([-lit, rows[r]])
        cnf.append([-lit, cols[c]])

    for i in range(p):
        for j in range(i + 1, p):
            cnf.append([-rows[i], -rows[j]])

    for i in range(q):
        for j in range(i + 1, q):
            cnf.append([-cols[i], -cols[j]])

    return cnf, curr


def _amo_commander(lits: list[int], top_id: int, group_size: int = 3) -> tuple[CNF, int]:
    cnf = CNF()
    curr = top_id

    def _encode_rec(variables: list[int]):
        nonlocal curr
        m = len(variables)
        if m <= 1:
            return
        if m <= group_size:
            for i in range(m):
                for j in range(i + 1, m):
                    cnf.append([-variables[i], -variables[j]])
            return

        commanders = []
        for i in range(0, m, group_size):
            grp = variables[i:i + group_size]
            for a in range(len(grp)):
                for b in range(a + 1, len(grp)):
                    cnf.append([-grp[a], -grp[b]])

            curr += 1
            cmd = curr
            commanders.append(cmd)

            for x in grp:
                cnf.append([-x, cmd])
            cnf.append([-cmd] + list(grp))

        _encode_rec(commanders)

    _encode_rec(lits)
    return cnf, curr


AMO_DISPATCHER = {
    "pairwise": _amo_pairwise,
    "binary": _amo_binary,
    "bitwise": _amo_binary,
    "seqcounter": _amo_seqcounter,
    "sequential_counter": _amo_seqcounter,
    "product": _amo_product,
    "commander": _amo_commander,
}


def encode_amo(lits: list[int], amo_type: str = "pairwise", top_id: int | None = None) -> tuple[CNF, int]:
    """Hàm điều phối mã hóa At-Most-One (AMO)."""
    key = amo_type.lower()
    if key not in AMO_DISPATCHER:
        raise ValueError(f"Unknown AMO type '{amo_type}'. Choose from {list(AMO_DISPATCHER.keys())}")
    curr_top = top_id if top_id is not None else (max(lits) if lits else 0)
    return AMO_DISPATCHER[key](lits, curr_top)


def encode_ass_s_b(graph: Graph, K: int, amo_type: str = "pairwise") -> CNF:
    """Mã hóa mô hình ASS-S-B cho đồ thị và ngưỡng màu K."""
    cnf = CNF()
    n = graph.num_vertices
    curr_top_id = n * K

    # 1. At-Least-One (ALO)
    for u in range(1, n + 1):
        cnf.append([var_id(u, i, K) for i in range(1, K + 1)])

    # 2. At-Most-One (AMO)
    if amo_type.lower() == "pairwise":
        for u in range(1, n + 1):
            for i in range(1, K):
                for j in range(i + 1, K + 1):
                    cnf.append([-var_id(u, i, K), -var_id(u, j, K)])
    else:
        for u in range(1, n + 1):
            lits = [var_id(u, i, K) for i in range(1, K + 1)]
            sub_cnf, curr_top_id = encode_amo(lits, amo_type=amo_type, top_id=curr_top_id)
            cnf.extend(sub_cnf.clauses)

    # 3. Separation constraint: |c(u) - c(v)| >= d
    for u, v, d in graph.edges:
        for i in range(1, K + 1):
            low = max(1, i - d + 1)
            high = min(K, i + d - 1)
            for j in range(low, high + 1):
                cnf.append([-var_id(u, i, K), -var_id(v, j, K)])

    return cnf


encode_pairwise = encode_ass_s_b
encode_direct = encode_ass_s_b


def encode_ass_s_b_binary(graph: Graph, K: int) -> CNF:
    return encode_ass_s_b(graph, K, amo_type="binary")


def encode_ass_s_b_seqcounter(graph: Graph, K: int) -> CNF:
    return encode_ass_s_b(graph, K, amo_type="seqcounter")


def encode_ass_s_b_product(graph: Graph, K: int) -> CNF:
    return encode_ass_s_b(graph, K, amo_type="product")


def encode_ass_s_b_commander(graph: Graph, K: int) -> CNF:
    return encode_ass_s_b(graph, K, amo_type="commander")


def decode_ass_s_b_model(model: list[int], num_vertices: int, K: int) -> dict[int, int]:
    """Trích xuất phép gán màu từ nghiệm của bộ giải SAT."""
    coloring: dict[int, int] = {}
    max_var = num_vertices * K

    for lit in model:
        if 0 < lit <= max_var:
            u = (lit - 1) // K + 1
            color = (lit - 1) % K + 1
            coloring[u] = color

    return coloring


decode_pairwise_model = decode_ass_s_b_model
decode_direct_model = decode_ass_s_b_model

