"""Path ranking and filtering strategies for medical alliance referral network."""


from ..models.graph import MedicalAllianceGraph


class PathRanker:
    """Ranks and filters referral paths based on multiple constraints.

    Supports:
    - Hard filtering: exclude insurance-incompatible paths
    - Soft ranking: weighted multi-dimensional scoring
    - Explanation data extraction for LLM generation
    """

    def __init__(
        self,
        graph: MedicalAllianceGraph,
        weights: dict[str, float] | None = None,
    ):
        """Initialize PathRanker.

        Args:
            graph: MedicalAllianceGraph containing hospitals and edges.
            weights: Optional dictionary of weights for scoring.
                Keys: 'distance', 'bed_availability', 'specialty_match', 'insurance'.
                If not provided, uses equal weights.
        """
        self.graph = graph
        self.weights = weights or {
            "distance": 0.3,
            "bed_availability": 0.4,
            "specialty_match": 0.2,
            "insurance": 0.1,
        }

    def filter_incompatible(
        self,
        paths: list[dict],
        require_insurance_compatible: bool = True,
    ) -> list[dict]:
        """Filter out paths that don't meet compatibility requirements.

        Args:
            paths: List of path result dictionaries.
            require_insurance_compatible: If True, exclude paths where
                insurance_compatible is False.

        Returns:
            Filtered list of paths.
        """
        if not require_insurance_compatible:
            return paths

        return [
            path for path in paths
            if path.get("insurance_compatible", True)
        ]

    def rank_paths(
        self,
        paths: list[dict],
        weights: dict[str, float] | None = None,
    ) -> list[dict]:
        """Rank paths by weighted multi-dimensional score.

        Args:
            paths: List of path result dictionaries.
            weights: Optional override weights for scoring.
                If not provided, uses instance weights.

        Returns:
            List of paths sorted by weighted score (descending).
            Each path dict gets an added 'weighted_score' field.
        """
        if not paths:
            return []

        effective_weights = weights or self.weights

        # Normalize weights to sum to 1
        total_weight = sum(effective_weights.values())
        if total_weight <= 0:
            effective_weights = {"distance": 0.25, "bed_availability": 0.25,
                                 "specialty_match": 0.25, "insurance": 0.25}
            total_weight = 1.0

        normalized_weights = {
            k: v / total_weight for k, v in effective_weights.items()
        }

        scored_paths = []
        for path in paths:
            score = self._calculate_weighted_score(path, normalized_weights)
            scored_path = dict(path)
            scored_path["weighted_score"] = score
            scored_paths.append(scored_path)

        # Sort by weighted_score descending (higher is better)
        scored_paths.sort(key=lambda x: x["weighted_score"], reverse=True)

        return scored_paths

    def _calculate_weighted_score(
        self,
        path: dict,
        weights: dict[str, float],
    ) -> float:
        """Calculate weighted score for a single path.

        Args:
            path: Path result dictionary.
            weights: Normalized weights dict.

        Returns:
            Weighted score (0-1, higher is better).
        """
        # Distance score: invert (lower distance = higher score)
        distance = path.get("distance_km", 0.0)
        # Normalize distance score based on typical range (0-100km)
        distance_score = max(0.0, 1.0 - distance / 100.0)

        # Bed availability: already 0-1
        bed_score = path.get("bed_availability", 0.0)

        # Specialty match: already 0-1
        specialty_score = path.get("specialty_match", 0.0)

        # Insurance: 1 if compatible, 0 if not
        insurance_score = 1.0 if path.get("insurance_compatible", True) else 0.0

        weighted = (
            weights.get("distance", 0.25) * distance_score +
            weights.get("bed_availability", 0.25) * bed_score +
            weights.get("specialty_match", 0.25) * specialty_score +
            weights.get("insurance", 0.25) * insurance_score
        )

        return weighted

    def extract_explanation_data(self, path: dict) -> dict:
        """Extract structured data for LLM path explanation.

        Args:
            path: Path result dictionary with edge_details.

        Returns:
            Dictionary containing explanation-relevant data:
            - hospital_names: List of hospital names in the path
            - total_distance: Total distance in km
            - total_time: Total transfer time estimate in minutes
            - bed_availability_avg: Average bed availability score
            - specialty_match_avg: Average specialty match score
            - insurance_compatible: Whether path is insurance compatible
            - advantages: List of advantage strings
            - disadvantages: List of disadvantage strings
        """
        hospital_names = []
        total_distance = path.get("distance_km", 0.0)
        total_time = 0.0
        bed_scores = []
        specialty_scores = []
        all_insurance_compatible = True

        edge_details = path.get("edge_details", [])
        for edge in edge_details:
            src_id = edge.get("source")
            tgt_id = edge.get("target")

            # Get hospital names
            if src_id and src_id not in hospital_names:
                hosp_data = self.graph.hospitals.get(src_id, {})
                hospital_names.append(hosp_data.get("name", src_id))
            if tgt_id and tgt_id not in hospital_names:
                hosp_data = self.graph.hospitals.get(tgt_id, {})
                hospital_names.append(hosp_data.get("name", tgt_id))

            total_time += edge.get("transfer_time_estimate", 0.0)
            bed_scores.append(edge.get("bed_availability_score", 0.5))
            specialty_scores.append(edge.get("specialty_match_score", 0.5))
            if not edge.get("insurance_compatible", True):
                all_insurance_compatible = False

        # Add target hospital name if not already included
        path_nodes = path.get("path", [])
        if path_nodes:
            last_hosp_id = path_nodes[-1]
            if hospital_names and hospital_names[-1] != last_hosp_id:
                hosp_data = self.graph.hospitals.get(last_hosp_id, {})
                last_name = hosp_data.get("name", last_hosp_id)
                if last_name not in hospital_names:
                    hospital_names.append(last_name)

        # Calculate averages
        bed_avg = sum(bed_scores) / len(bed_scores) if bed_scores else 0.0
        specialty_avg = sum(specialty_scores) / len(specialty_scores) if specialty_scores else 0.0

        # Identify advantages and disadvantages
        advantages = []
        disadvantages = []

        if bed_avg >= 0.7:
            advantages.append(f"床位充裕（平均指数{bed_avg:.2f}）")
        elif bed_avg < 0.4:
            disadvantages.append(f"床位紧张（平均指数{bed_avg:.2f}）")

        if specialty_avg >= 0.8:
            advantages.append(f"专科匹配度高（平均{specialty_avg:.2f}）")
        elif specialty_avg < 0.5:
            disadvantages.append(f"专科匹配度低（平均{specialty_avg:.2f}）")

        if total_distance < 20:
            advantages.append(f"距离近（仅{total_distance:.1f}公里）")
        elif total_distance > 50:
            disadvantages.append(f"距离较远（{total_distance:.1f}公里）")

        if all_insurance_compatible:
            advantages.append("医保可覆盖")
        else:
            disadvantages.append("存在医保不可覆盖段")

        return {
            "hospital_names": hospital_names,
            "total_distance": total_distance,
            "total_time": total_time,
            "bed_availability_avg": bed_avg,
            "specialty_match_avg": specialty_avg,
            "insurance_compatible": all_insurance_compatible,
            "advantages": advantages,
            "disadvantages": disadvantages,
            "num_hops": len(path_nodes) - 1 if path_nodes else 0,
        }

    def rank_and_filter(
        self,
        paths: list[dict],
        require_insurance_compatible: bool = True,
        weights: dict[str, float] | None = None,
    ) -> list[dict]:
        """Apply hard filtering then soft ranking.

        Args:
            paths: List of path result dictionaries.
            require_insurance_compatible: If True, filter out incompatible paths.
            weights: Optional override weights for ranking.

        Returns:
            Filtered and ranked paths.
        """
        filtered = self.filter_incompatible(paths, require_insurance_compatible)
        ranked = self.rank_paths(filtered, weights)
        return ranked


def filter_incompatible(
    paths: list[dict],
    require_insurance_compatible: bool = True,
) -> list[dict]:
    """Standalone function to filter insurance-incompatible paths.

    Args:
        paths: List of path result dictionaries.
        require_insurance_compatible: If True, exclude paths where
            insurance_compatible is False.

    Returns:
        Filtered list of paths.
    """
    if not require_insurance_compatible:
        return paths

    return [
        path for path in paths
        if path.get("insurance_compatible", True)
    ]


def rank_paths(
    paths: list[dict],
    weights: dict[str, float] | None = None,
) -> list[dict]:
    """Standalone function to rank paths by weighted score.

    Args:
        paths: List of path result dictionaries.
        weights: Optional weights for scoring.

    Returns:
        Paths sorted by weighted score (descending).
    """
    if not paths:
        return []

    effective_weights = weights or {
        "distance": 0.3,
        "bed_availability": 0.4,
        "specialty_match": 0.2,
        "insurance": 0.1,
    }

    # Normalize weights to sum to 1
    total_weight = sum(effective_weights.values())
    if total_weight <= 0:
        effective_weights = {"distance": 0.25, "bed_availability": 0.25,
                             "specialty_match": 0.25, "insurance": 0.25}
        total_weight = 1.0

    normalized_weights = {
        k: v / total_weight for k, v in effective_weights.items()
    }

    scored_paths = []
    for path in paths:
        # Calculate scores
        distance = path.get("distance_km", 0.0)
        distance_score = max(0.0, 1.0 - distance / 100.0)
        bed_score = path.get("bed_availability", 0.0)
        specialty_score = path.get("specialty_match", 0.0)
        insurance_score = 1.0 if path.get("insurance_compatible", True) else 0.0

        weighted = (
            normalized_weights.get("distance", 0.25) * distance_score +
            normalized_weights.get("bed_availability", 0.25) * bed_score +
            normalized_weights.get("specialty_match", 0.25) * specialty_score +
            normalized_weights.get("insurance", 0.25) * insurance_score
        )

        scored_path = dict(path)
        scored_path["weighted_score"] = weighted
        scored_paths.append(scored_path)

    scored_paths.sort(key=lambda x: x["weighted_score"], reverse=True)
    return scored_paths
