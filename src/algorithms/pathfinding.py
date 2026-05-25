"""Dijkstra and A* pathfinding algorithms for medical alliance referral network."""

import heapq
from collections.abc import Callable

from ..models.graph import MedicalAllianceGraph, ReferralEdge


def dijkstra_single_constraint(
    graph: MedicalAllianceGraph,
    source_id: str,
    target_id: str,
    weight_attr: str = "distance_km",
) -> tuple[list[str] | None, float | None]:
    """Find shortest path between two hospitals using Dijkstra's algorithm.

    Args:
        graph: MedicalAllianceGraph containing hospitals and edges.
        source_id: Source hospital identifier.
        target_id: Target hospital identifier.
        weight_attr: Weight attribute to use for pathfinding.
            Must be 'distance_km' or 'transfer_time_estimate'.

    Returns:
        A tuple of (path, total_weight) where:
            - path: List of hospital IDs representing the shortest path,
                    or None if no path exists
            - total_weight: Total accumulated weight along the path,
                          or None if no path exists

    Raises:
        ValueError: If source_id or target_id is not in the graph,
                    or if weight_attr is invalid.
    """
    if source_id not in graph.hospitals:
        raise ValueError(f"Source hospital {source_id} not found in graph")
    if target_id not in graph.hospitals:
        raise ValueError(f"Target hospital {target_id} not found in graph")

    valid_weights = {"distance_km", "transfer_time_estimate"}
    if weight_attr not in valid_weights:
        raise ValueError(
            f"Invalid weight_attr '{weight_attr}'. Must be one of {valid_weights}"
        )

    # Build adjacency list for efficient neighbor lookup
    adjacency: dict[str, list[tuple[str, ReferralEdge]]] = {
        hosp_id: [] for hosp_id in graph.hospitals
    }
    for edge in graph.edges:
        if edge.source_hospital_id in adjacency:
            adjacency[edge.source_hospital_id].append(
                (edge.target_hospital_id, edge)
            )

    # Dijkstra's algorithm
    # Priority queue: (distance, current_node, path)
    pq: list[tuple[float, str, list[str]]] = [(0.0, source_id, [source_id])]
    visited: set[str] = set()

    while pq:
        current_dist, current_node, path = heapq.heappop(pq)

        if current_node in visited:
            continue

        visited.add(current_node)

        # Found target
        if current_node == target_id:
            return (path, current_dist)

        # Explore neighbors
        if current_node in adjacency:
            for neighbor_id, edge in adjacency[current_node]:
                if neighbor_id in visited:
                    continue

                edge_weight = getattr(edge, weight_attr)
                new_dist = current_dist + edge_weight
                new_path = [*path, neighbor_id]

                heapq.heappush(pq, (new_dist, neighbor_id, new_path))

    # No path found
    return (None, None)


def haversine_distance(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Calculate the great-circle distance between two points on Earth.

    Uses the Haversine formula to compute distance in kilometers.

    Args:
        lat1: Latitude of first point in degrees.
        lon1: Longitude of first point in degrees.
        lat2: Latitude of second point in degrees.
        lon2: Longitude of second point in degrees.

    Returns:
        Distance in kilometers between the two points.
    """
    import math

    r = 6371.0  # Earth's radius in kilometers

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return r * c


def a_star_search(
    graph: MedicalAllianceGraph,
    source_id: str,
    target_id: str,
    heuristic_func: Callable | None = None,
) -> tuple[list[str] | None, float | None]:
    """Find shortest path between two hospitals using A* algorithm.

    Args:
        graph: MedicalAllianceGraph containing hospitals and edges.
        source_id: Source hospital identifier.
        target_id: Target hospital identifier.
        heuristic_func: Optional function(hospital_id, target_id) -> float
                        that estimates remaining distance.
                        If None, uses haversine distance based on coordinates.

    Returns:
        A tuple of (path, total_cost) where:
            - path: List of hospital IDs representing the optimal path,
                    or None if no path exists
            - total_cost: Total actual cost along the path (g-score),
                          or None if no path exists
    """
    if source_id not in graph.hospitals:
        raise ValueError(f"Source hospital {source_id} not found in graph")
    if target_id not in graph.hospitals:
        raise ValueError(f"Target hospital {target_id} not found in graph")

    # Build adjacency list
    adjacency: dict[str, list[tuple[str, ReferralEdge]]] = {
        hosp_id: [] for hosp_id in graph.hospitals
    }
    for edge in graph.edges:
        if edge.source_hospital_id in adjacency:
            adjacency[edge.source_hospital_id].append(
                (edge.target_hospital_id, edge)
            )

    # Default heuristic: haversine distance to target
    target_hospital = graph.hospitals[target_id]

    def default_heuristic(node_id: str) -> float:
        if node_id not in graph.hospitals:
            return float("inf")
        node = graph.hospitals[node_id]
        return haversine_distance(
            node["latitude"],
            node["longitude"],
            target_hospital["latitude"],
            target_hospital["longitude"],
        )

    if heuristic_func is None:
        heuristic_func = default_heuristic

    # A* algorithm
    # Priority queue: (f_score, g_score, current_node, path)
    # f_score = g_score + h_score
    g_scores: dict[str, float] = {source_id: 0.0}
    h_scores: dict[str, float] = {source_id: heuristic_func(source_id)}

    pq: list[tuple[float, float, str, list[str]]] = [
        (h_scores[source_id], 0.0, source_id, [source_id])
    ]
    visited: set[str] = set()

    while pq:
        _f_score, g_score, current_node, path = heapq.heappop(pq)

        if current_node in visited:
            continue

        visited.add(current_node)

        # Found target
        if current_node == target_id:
            return (path, g_score)

        # Explore neighbors
        if current_node in adjacency:
            for neighbor_id, edge in adjacency[current_node]:
                if neighbor_id in visited:
                    continue

                edge_cost = edge.distance_km
                tentative_g = g_score + edge_cost

                if neighbor_id not in g_scores or tentative_g < g_scores[neighbor_id]:
                    g_scores[neighbor_id] = tentative_g
                    h = heuristic_func(neighbor_id)
                    h_scores[neighbor_id] = h
                    f = tentative_g + h
                    new_path = [*path, neighbor_id]
                    heapq.heappush(pq, (f, tentative_g, neighbor_id, new_path))

    # No path found
    return (None, None)
