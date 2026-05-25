"""Referral Path Recommender - integrates all components for optimal path finding."""


from ..algorithms.multi_constraint import multi_constraint_dijkstra, top_k_paths
from ..algorithms.ranking import PathRanker
from ..graph.queries import GraphQueries
from ..llm.explainer import ReferralPathExplainer
from ..models.graph import MedicalAllianceGraph


class ReferralPathRecommender:
    """Unified interface for finding optimal referral paths.

    Integrates:
    - GraphBuilder (via MedicalAllianceGraph)
    - MultiConstraintDijkstra for path finding
    - PathRanker for filtering and ranking
    - ReferralPathExplainer for LLM-based explanations

    Provides a single entry point: find_optimal_referral_path()
    """

    def __init__(
        self,
        graph: MedicalAllianceGraph,
        api_key: str | None = None,
        model_name: str = "claude-sonnet-4-6-20250514",
        default_weights: dict[str, float] | None = None,
    ):
        """Initialize the recommender.

        Args:
            graph: MedicalAllianceGraph containing hospitals and edges.
            api_key: Optional API key for LLM explanation generation.
            model_name: LLM model name (default: claude-sonnet-4-6-20250514).
            default_weights: Default constraint weights. If not provided,
                uses {'distance': 0.3, 'bed_availability': 0.4,
                      'specialty_match': 0.2, 'insurance': 0.1}.
        """
        self.graph = graph
        self.graph_queries = GraphQueries(graph)
        self.ranker = PathRanker(graph, weights=default_weights)
        self.explainer = ReferralPathExplainer(api_key=api_key, model_name=model_name)
        self.default_weights = default_weights or {
            "distance": 0.3,
            "bed_availability": 0.4,
            "specialty_match": 0.2,
            "insurance": 0.1,
        }

    def _find_target_hospitals(
        self,
        target_department: str,
    ) -> list[str]:
        """Find hospitals that have the specified department.

        Args:
            target_department: Department name (e.g., '心内科').

        Returns:
            List of hospital IDs that have the target department.
        """
        # Find departments matching the target name
        matching_hospitals = set()
        for dept in self.graph.departments.values():
            if dept.get("name") == target_department:
                matching_hospitals.add(dept.get("hospital_id"))
        return list(matching_hospitals)

    def _build_constraint_weights(
        self,
        constraints: dict[str, float] | None = None,
    ) -> dict[str, float]:
        """Build constraint weights dictionary.

        Args:
            constraints: Optional override weights.

        Returns:
            Dictionary of constraint weights.
        """
        if constraints:
            return {
                "distance": constraints.get("distance", self.default_weights["distance"]),
                "bed_availability": constraints.get(
                    "bed_availability", self.default_weights["bed_availability"]
                ),
                "specialty_match": constraints.get(
                    "specialty_match", self.default_weights["specialty_match"]
                ),
                "insurance": constraints.get("insurance", self.default_weights["insurance"]),
            }
        return self.default_weights

    def find_optimal_referral_path(
        self,
        source_hospital_id: str,
        target_department: str,
        constraints: dict[str, float] | None = None,
        top_k: int = 3,
        require_insurance_compatible: bool = True,
    ) -> dict:
        """Find optimal referral paths from source to target department.

        Args:
            source_hospital_id: Source hospital identifier.
            target_department: Target department name (e.g., '心内科').
            constraints: Optional constraint weights override.
                Keys: 'distance', 'bed_availability', 'specialty_match', 'insurance'.
                Values should be 0-1 floats representing relative importance.
            top_k: Number of top paths to return (default: 3).
            require_insurance_compatible: If True, filter out insurance-incompatible
                paths (default: True).

        Returns:
            Dictionary containing:
                - paths: List of path result dicts with explanation_data attached
                - explanations: List of natural language explanations (parallel to paths)
                - source_hospital: Source hospital info dict
                - target_department: Target department name
                - weights: Weights used for ranking
                - num_candidates: Total paths found before filtering

        Raises:
            ValueError: If source hospital not found or no target hospitals found.
        """
        # Validate source hospital
        source_hospital = self.graph_queries.get_hospital_by_id(source_hospital_id)
        if not source_hospital:
            raise ValueError(f"Source hospital {source_hospital_id} not found")

        # Find target hospitals with the desired department
        target_hospitals = self._find_target_hospitals(target_department)
        if not target_hospitals:
            raise ValueError(
                f"No hospitals found with department '{target_department}'"
            )

        # Build constraint weights
        weights = self._build_constraint_weights(constraints)

        # Find paths to each target hospital
        all_paths: list[dict] = []
        for target_id in target_hospitals:
            if target_id == source_hospital_id:
                continue  # Skip if source == target
            try:
                paths = multi_constraint_dijkstra(
                    self.graph,
                    source_hospital_id,
                    target_id,
                    weights,
                )
                all_paths.extend(paths)
            except ValueError:
                # No path found to this target, skip
                continue

        if not all_paths:
            return {
                "paths": [],
                "explanations": [],
                "source_hospital": source_hospital,
                "target_department": target_department,
                "weights": weights,
                "num_candidates": 0,
            }

        # Filter and rank
        filtered_paths = self.ranker.rank_and_filter(
            all_paths,
            require_insurance_compatible=require_insurance_compatible,
            weights=weights,
        )

        # Take top-k
        final_paths = top_k_paths(filtered_paths, k=top_k, sort_by="weighted_score")

        # Extract explanation data and generate explanations
        paths_with_explanations = []
        explanations = []

        for path in final_paths:
            # Attach explanation data to path
            explanation_data = self.ranker.extract_explanation_data(path)
            path_with_data = dict(path)
            path_with_data["explanation_data"] = explanation_data
            paths_with_explanations.append(path_with_data)

            # Generate explanation
            explanation = self.explainer.explain_path(explanation_data)
            explanations.append(explanation)

        return {
            "paths": paths_with_explanations,
            "explanations": explanations,
            "source_hospital": source_hospital,
            "target_department": target_department,
            "weights": weights,
            "num_candidates": len(all_paths),
        }

    def list_hospitals(self) -> list[dict]:
        """List all hospitals in the network.

        Returns:
            List of hospital data dicts.
        """
        return list(self.graph.hospitals.values())

    def list_departments(
        self,
        hospital_id: str | None = None,
    ) -> list[dict]:
        """List departments, optionally filtered by hospital.

        Args:
            hospital_id: Optional hospital ID to filter by.

        Returns:
            List of department data dicts.
        """
        if hospital_id:
            return self.graph_queries.get_departments_by_hospital(hospital_id)
        return list(self.graph.departments.values())

    def hospital_info(self, hospital_id: str) -> dict | None:
        """Get detailed hospital information.

        Args:
            hospital_id: Hospital identifier.

        Returns:
            Hospital data dict or None if not found.
        """
        return self.graph_queries.get_hospital_by_id(hospital_id)
