"""Graph shortest-path algorithms suite for baseline comparison and verification.

Supports weighted directed and undirected graphs represented as adjacency lists:
{ node: [(neighbor, weight), ...] }
"""
import heapq
import math
from typing import Dict, List, Optional, Tuple

Graph = Dict[int, List[Tuple[int, float]]]


def dijkstra(graph: Graph, start: int, target: Optional[int] = None) -> Tuple[Dict[int, float], Dict[int, Optional[int]]]:
    """Dijkstra's Algorithm with binary min-heap priority queue.
    
    Returns (distances, predecessors).
    Complexity: O((V + E) log V).
    """
    distances: Dict[int, float] = {node: math.inf for node in graph}
    predecessors: Dict[int, Optional[int]] = {node: None for node in graph}

    if start not in graph:
        return distances, predecessors

    distances[start] = 0.0
    pq: List[Tuple[float, int]] = [(0.0, start)]
    visited = set()

    while pq:
        curr_dist, u = heapq.heappop(pq)

        if u in visited:
            continue
        visited.add(u)

        if target is not None and u == target:
            break

        if curr_dist > distances[u]:
            continue

        for v, weight in graph.get(u, []):
            if weight < 0:
                raise ValueError("Dijkstra does not support negative edge weights")
            new_dist = curr_dist + weight
            if new_dist < distances.get(v, math.inf):
                distances[v] = new_dist
                predecessors[v] = u
                heapq.heappush(pq, (new_dist, v))

    return distances, predecessors


def bellman_ford(graph: Graph, start: int) -> Tuple[Dict[int, float], Dict[int, Optional[int]]]:
    """Bellman-Ford Algorithm supporting negative weights and detecting negative cycles.
    
    Complexity: O(V * E).
    """
    nodes = list(graph.keys())
    distances: Dict[int, float] = {node: math.inf for node in nodes}
    predecessors: Dict[int, Optional[int]] = {node: None for node in nodes}

    if start not in distances:
        return distances, predecessors

    distances[start] = 0.0

    edges: List[Tuple[int, int, float]] = []
    for u, neighbors in graph.items():
        for v, weight in neighbors:
            edges.append((u, v, weight))

    # Relax edges |V| - 1 times
    for _ in range(len(nodes) - 1):
        updated = False
        for u, v, w in edges:
            if distances[u] != math.inf and distances[u] + w < distances[v]:
                distances[v] = distances[u] + w
                predecessors[v] = u
                updated = True
        if not updated:
            break

    # Check for negative-weight cycles
    for u, v, w in edges:
        if distances[u] != math.inf and distances[u] + w < distances[v]:
            raise ValueError("Graph contains a negative-weight cycle")

    return distances, predecessors


def a_star(
    graph: Graph,
    start: int,
    target: int,
    heuristic: Dict[int, float]
) -> Tuple[Optional[float], List[int]]:
    """A* Search Algorithm with admissible heuristic.
    
    Returns (total_distance, path).
    """
    if start not in graph or target not in graph:
        return None, []

    open_set: List[Tuple[float, float, int]] = []
    heapq.heappush(open_set, (heuristic.get(start, 0.0), 0.0, start))

    came_from: Dict[int, int] = {}
    g_score: Dict[int, float] = {node: math.inf for node in graph}
    g_score[start] = 0.0

    while open_set:
        _, current_g, current = heapq.heappop(open_set)

        if current == target:
            # Reconstruct path
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return g_score[target], path

        if current_g > g_score[current]:
            continue

        for neighbor, weight in graph.get(current, []):
            tentative_g = current_g + weight
            if tentative_g < g_score.get(neighbor, math.inf):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score = tentative_g + heuristic.get(neighbor, 0.0)
                heapq.heappush(open_set, (f_score, tentative_g, neighbor))

    return None, []
