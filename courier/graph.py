"""Customer road graph and Dijkstra's shortest-path algorithm."""
from __future__ import annotations

import heapq
from typing import List, Optional, Tuple

INF = float("inf")


class Graph:
    """Undirected, weighted road network stored as an adjacency list.

    adj[u] holds (neighbour, road_length_km) pairs. Each road is stored in both
    directions, so memory is O(V + E) instead of O(V^2).
    """

    def __init__(self, num_nodes: int) -> None:
        self.num_nodes = num_nodes
        self.adj: List[List[Tuple[int, float]]] = [[] for _ in range(num_nodes)]

    def add_edge(self, u: int, v: int, weight: float) -> None:
        if not (0 <= u < self.num_nodes and 0 <= v < self.num_nodes):
            raise ValueError(f"road ({u}, {v}) uses a node that does not exist")
        if u == v:
            raise ValueError(f"road ({u}, {v}) starts and ends at the same node")
        if weight < 0:
            raise ValueError(f"road ({u}, {v}) has a negative length ({weight})")
        self.adj[u].append((v, weight))
        self.adj[v].append((u, weight))

    @property
    def num_edges(self) -> int:
        return sum(len(neighbours) for neighbours in self.adj) // 2


def dijkstra(graph: Graph, source: int,
             target: Optional[int] = None) -> Tuple[List[float], List[int]]:
    """Shortest road distances from `source`.

    Returns (dist, prev):
      dist[v] -- length of the shortest path from source to v (inf if unreachable)
      prev[v] -- the node just before v on that path (-1 for the source / unreachable)
    If `target` is given, the search stops as soon as the target is settled.

    Implementation: binary heap with lazy deletion, O((V + E) log V).
    """
    dist = [INF] * graph.num_nodes
    prev = [-1] * graph.num_nodes
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue          # stale heap entry: a shorter path to u was already settled
        if u == target:
            break             # target is final, no need to explore further
        for v, w in graph.adj[u]:
            candidate = d + w
            if candidate < dist[v]:
                dist[v] = candidate
                prev[v] = u
                heapq.heappush(heap, (candidate, v))
    return dist, prev


def reconstruct_path(prev: List[int], source: int, target: int) -> List[int]:
    """Walk the prev[] pointers back from target to source. Returns [] if unreachable."""
    if target != source and prev[target] == -1:
        return []
    path = []
    node = target
    while True:
        path.append(node)
        if node == source:
            break
        node = prev[node]
    path.reverse()
    return path


def shortest_path(graph: Graph, source: int, target: int) -> Tuple[float, List[int]]:
    """Convenience wrapper: (distance, list of nodes) for one source-target pair."""
    dist, prev = dijkstra(graph, source, target)
    return dist[target], reconstruct_path(prev, source, target)
