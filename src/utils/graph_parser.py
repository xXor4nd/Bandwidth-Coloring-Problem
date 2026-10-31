class Graph:
    def __init__(self, num_vertices: int, edges: list[tuple[int, int, int]], adj: dict[int, list[tuple[int, int]]]):
        self.num_vertices = num_vertices
        self.edges = edges
        self.adj = adj

    def __repr__(self) -> str:
        return f"Graph(vertices={self.num_vertices}, edges={len(self.edges)})"


def parse_dimacs_col(filepath: str) -> Graph:
    edges_map: dict[tuple[int, int], int] = {}
    num_vertices = 0

    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("c"):
                continue

            parts = line.split()
            if parts[0] == "p":
                num_vertices = int(parts[2])
            elif parts[0] == "e":
                u = int(parts[1])
                v = int(parts[2])
                d = int(parts[3])
                if u == v:
                    continue
                if u > v:
                    u, v = v, u
                edges_map[(u, v)] = max(edges_map.get((u, v), 0), d)

    edges = sorted((u, v, d) for (u, v), d in edges_map.items())
    adj: dict[int, list[tuple[int, int]]] = {i: [] for i in range(1, num_vertices + 1)}
    for u, v, d in edges:
        adj[u].append((v, d))
        adj[v].append((u, d))

    return Graph(num_vertices=num_vertices, edges=edges, adj=adj)
