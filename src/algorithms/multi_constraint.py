"""Multi-constraint weighted path search for medical alliance referral network."""

import heapq

from ..models.graph import MedicalAllianceGraph, ReferralEdge


def normalize_scores(
    graph: MedicalAllianceGraph,
) -> tuple[dict[str, float], dict[str, float], dict[str, float]]:
    """Normalize edge scores across all edges for each dimension.

    Args:
        graph: MedicalAllianceGraph containing all edges.

    Returns:
        A tuple of (distance_norm, bed_norm, specialty_norm) where each is a
        dict mapping edge identity (source_id:target_id) to normalized score (0-1).
        Distance is normalized inversely (lower is better, so 1 - normalized).
    """
    if not graph.edges:
        return {}, {}, {}

    # Collect all scores for normalization
    distances = []
    bed_scores = []
    specialty_scores = []

    for edge in graph.edges:
        distances.append(edge.distance_km)
        bed_scores.append(edge.bed_availability_score)
        specialty_scores.append(edge.specialty_match_score)

    # Find min/max for each dimension
    min_dist, max_dist = min(distances), max(distances)
    min_bed, max_bed = min(bed_scores), max(bed_scores)
    min_spec, max_spec = min(specialty_scores), max(specialty_scores)

    distance_norm = {}
    bed_norm = {}
    specialty_norm = {}

    for edge in graph.edges:
        edge_key = f"{edge.source_hospital_id}:{edge.target_hospital_id}"

        # Normalize distance (invert: lower distance = better = higher score)
        if max_dist > min_dist:
            dist_normalized = 1 - (edge.distance_km - min_dist) / (max_dist - min_dist)
        else:
            dist_normalized = 1.0
        distance_norm[edge_key] = dist_normalized

        # Normalize bed availability (higher = better)
        if max_bed > min_bed:
            bed_norm[edge_key] = (edge.bed_availability_score - min_bed) / (max_bed - min_bed)
        else:
            bed_norm[edge_key] = 1.0

        # Normalize specialty match (higher = better)
        if max_spec > min_spec:
            specialty_norm[edge_key] = (
                edge.specialty_match_score - min_spec
            ) / (max_spec - min_spec)
        else:
            specialty_norm[edge_key] = 1.0

    return distance_norm, bed_norm, specialty_norm


def multi_constraint_dijkstra(
    graph: MedicalAllianceGraph,
    source_id: str,
    target_id: str,
    weights: dict[str, float],
) -> list[dict]:
    """Find top-k shortest paths using Dijkstra with multiple constraints.

    Args:
        graph: MedicalAllianceGraph containing hospitals and edges.
        source_id: Source hospital identifier.
        target_id: Target hospital identifier.
        weights: Dictionary of constraint weights with keys:
            - 'distance': weight for distance (0-1)
            - 'bed_availability': weight for bed availability (0-1)
            - 'specialty_match': weight for specialty match (0-1)
            - 'insurance': weight for insurance compatibility (0-1)

    Returns:
        List of path result dictionaries, each containing:
            - path: List of hospital IDs
            - total_cost: Combined weighted cost
            - distance_km: Actual distance in km
            - bed_availability: Bed availability score
            - specialty_match: Specialty match score
            - insurance_compatible: Insurance compatibility flag
            - edge_details: List of edge information dicts
    """
    if source_id not in graph.hospitals:
        raise ValueError(f"Source hospital {source_id} not found in graph")
    if target_id not in graph.hospitals:
        raise ValueError(f"Target hospital {target_id} not found in graph")

    # Normalize scores across all edges
    dist_norm, bed_norm, spec_norm = normalize_scores(graph)

    # Build adjacency list
    adjacency: dict[str, list[tuple[str, ReferralEdge]]] = {
        hosp_id: [] for hosp_id in graph.hospitals
    }
    for edge in graph.edges:
        if edge.source_hospital_id in adjacency:
            adjacency[edge.source_hospital_id].append(
                (edge.target_hospital_id, edge)
            )

    # Extract weights with defaults
    w_distance = weights.get("distance", 0.3)
    w_bed = weights.get("bed_availability", 0.4)
    w_specialty = weights.get("specialty_match", 0.2)
    w_insurance = weights.get("insurance", 0.1)

    # Check insurance compatibility flag weight
    # If insurance weight > 0, incompatible edges should be heavily penalized
    insurance_penalty = 1000.0 if w_insurance > 0 else 0.0

    # Priority queue: (cost, current_node, path, accumulated_metrics)
    pq: list[tuple[float, str, list[str], dict]] = [
        (0.0, source_id, [source_id], {
            "distance_km": 0.0,
            "bed_availability": 0.0,
            "specialty_match": 0.0,
            "insurance_score": 0.0,
        })
    ]
    visited: dict[str, float] = {source_id: 0.0}

    results: list[dict] = []
    k = 3  # Return top-3 paths

    while pq and len(results) < k:
        current_cost, current_node, path, metrics = heapq.heappop(pq)

        # Found target
        if current_node == target_id:
            edge_details = []
            for i in range(len(path) - 1):
                src, tgt = path[i], path[i + 1]
                edge_key = f"{src}:{tgt}"
                # Find the actual edge
                for edge in graph.edges:
                    if edge.source_hospital_id == src and edge.target_hospital_id == tgt:
                        edge_details.append({
                            "source": src,
                            "target": tgt,
                            "distance_km": edge.distance_km,
                            "bed_availability_score": edge.bed_availability_score,
                            "specialty_match_score": edge.specialty_match_score,
                            "insurance_compatible": edge.insurance_compatible,
                            "transfer_time_estimate": edge.transfer_time_estimate,
                        })
                        break

            results.append({
                "path": path,
                "total_cost": current_cost,
                "distance_km": metrics["distance_km"],
                "bed_availability": metrics["bed_availability"],
                "specialty_match": metrics["specialty_match"],
                "insurance_compatible": metrics["insurance_score"] > 0,
                "edge_details": edge_details,
            })
            continue

        # Explore neighbors
        if current_node in adjacency:
            for neighbor_id, edge in adjacency[current_node]:
                edge_key = f"{current_node}:{neighbor_id}"

                # Get normalized scores
                norm_dist = dist_norm.get(edge_key, 0.5)
                norm_bed = bed_norm.get(edge_key, 0.5)
                norm_spec = spec_norm.get(edge_key, 0.5)

                # Insurance handling
                if not edge.insurance_compatible and w_insurance > 0:
                    edge_cost = insurance_penalty
                    insurance_score = 0.0
                else:
                    # Calculate weighted cost (we maximize scores, so cost = 1 - score)
                    edge_cost = (
                        w_distance * (1 - norm_dist) +
                        w_bed * (1 - norm_bed) +
                        w_specialty * (1 - norm_spec) +
                        w_insurance * 0.0  # Already handled above
                    )
                    insurance_score = 1.0 if edge.insurance_compatible else 0.0

                new_cost = current_cost + edge_cost
                new_metrics = {
                    "distance_km": metrics["distance_km"] + edge.distance_km,
                    "bed_availability": metrics["bed_availability"] + edge.bed_availability_score,
                    "specialty_match": metrics["specialty_match"] + edge.specialty_match_score,
                    "insurance_score": metrics["insurance_score"] + insurance_score,
                }

                # Only proceed if we haven't visited with lower cost
                if neighbor_id not in visited or new_cost < visited[neighbor_id]:
                    visited[neighbor_id] = new_cost
                    new_path = [*path, neighbor_id]
                    heapq.heappush(pq, (new_cost, neighbor_id, new_path, new_metrics))

    return results


def top_k_paths(
    paths: list[dict],
    k: int = 3,
    sort_by: str = "total_cost",
) -> list[dict]:
    """Extract top-k paths from a list of path results.

    Args:
        paths: List of path result dictionaries.
        k: Number of top paths to return.
        sort_by: Field to sort by (default: 'total_cost').

    Returns:
        Top-k paths sorted by the specified field.
    """
    if not paths:
        return []

    # Sort by specified field
    sorted_paths = sorted(paths, key=lambda x: x.get(sort_by, float("inf")))

    return sorted_paths[:k]
