"""Tests for path ranking and filtering algorithms."""

import pytest

from src.algorithms.ranking import (
    PathRanker,
    filter_incompatible,
    rank_paths,
)
from src.models.graph import MedicalAllianceGraph, ReferralEdge


@pytest.fixture
def sample_graph() -> MedicalAllianceGraph:
    """Create a sample graph for testing."""
    hospitals = {
        "hospital_001": {
            "id": "hospital_001",
            "name": "市第一人民医院",
            "level": "三级甲等",
            "latitude": 31.2304,
            "longitude": 121.4737,
            "medical_insurance_area": "上海市",
        },
        "hospital_002": {
            "id": "hospital_002",
            "name": "区中心医院",
            "level": "三级乙等",
            "latitude": 31.3204,
            "longitude": 121.5537,
            "medical_insurance_area": "上海市",
        },
        "hospital_003": {
            "id": "hospital_003",
            "name": "社区服务中心",
            "level": "二级医院",
            "latitude": 31.4104,
            "longitude": 121.6337,
            "medical_insurance_area": "上海市",
        },
    }

    edges = [
        ReferralEdge(
            source_hospital_id="hospital_001",
            target_hospital_id="hospital_002",
            distance_km=10.0,
            bed_availability_score=0.8,
            specialty_match_score=0.9,
            insurance_compatible=True,
            transfer_time_estimate=20.0,
        ),
        ReferralEdge(
            source_hospital_id="hospital_002",
            target_hospital_id="hospital_003",
            distance_km=5.0,
            bed_availability_score=0.6,
            specialty_match_score=0.7,
            insurance_compatible=True,
            transfer_time_estimate=15.0,
        ),
        ReferralEdge(
            source_hospital_id="hospital_001",
            target_hospital_id="hospital_003",
            distance_km=20.0,
            bed_availability_score=0.5,
            specialty_match_score=0.6,
            insurance_compatible=False,  # Incompatible
            transfer_time_estimate=35.0,
        ),
    ]

    return MedicalAllianceGraph(hospitals=hospitals, departments={}, edges=edges)


@pytest.fixture
def sample_paths() -> list[dict]:
    """Create sample path results for testing."""
    return [
        {
            "path": ["hospital_001", "hospital_002", "hospital_003"],
            "total_cost": 0.5,
            "distance_km": 15.0,
            "bed_availability": 0.7,
            "specialty_match": 0.8,
            "insurance_compatible": True,
            "edge_details": [
                {
                    "source": "hospital_001",
                    "target": "hospital_002",
                    "distance_km": 10.0,
                    "bed_availability_score": 0.8,
                    "specialty_match_score": 0.9,
                    "insurance_compatible": True,
                    "transfer_time_estimate": 20.0,
                },
                {
                    "source": "hospital_002",
                    "target": "hospital_003",
                    "distance_km": 5.0,
                    "bed_availability_score": 0.6,
                    "specialty_match_score": 0.7,
                    "insurance_compatible": True,
                    "transfer_time_estimate": 15.0,
                },
            ],
        },
        {
            "path": ["hospital_001", "hospital_003"],
            "total_cost": 0.8,
            "distance_km": 20.0,
            "bed_availability": 0.5,
            "specialty_match": 0.6,
            "insurance_compatible": False,
            "edge_details": [
                {
                    "source": "hospital_001",
                    "target": "hospital_003",
                    "distance_km": 20.0,
                    "bed_availability_score": 0.5,
                    "specialty_match_score": 0.6,
                    "insurance_compatible": False,
                    "transfer_time_estimate": 35.0,
                },
            ],
        },
        {
            "path": ["hospital_001", "hospital_002", "hospital_003", "hospital_001"],
            "total_cost": 0.3,
            "distance_km": 30.0,
            "bed_availability": 0.65,
            "specialty_match": 0.75,
            "insurance_compatible": True,
            "edge_details": [],
        },
    ]


class TestFilterIncompatible:
    """Tests for filter_incompatible function."""

    def test_filter_removes_incompatible(self, sample_paths: list[dict]) -> None:
        """Test that incompatible paths are filtered out."""
        filtered = filter_incompatible(sample_paths, require_insurance_compatible=True)

        assert len(filtered) == 2
        for path in filtered:
            assert path["insurance_compatible"] is True

    def test_filter_keeps_all_when_disabled(self, sample_paths: list[dict]) -> None:
        """Test that all paths are kept when filtering is disabled."""
        filtered = filter_incompatible(sample_paths, require_insurance_compatible=False)

        assert len(filtered) == 3

    def test_filter_empty_list(self) -> None:
        """Test filtering empty list."""
        filtered = filter_incompatible([], require_insurance_compatible=True)
        assert filtered == []


class TestRankPaths:
    """Tests for rank_paths function."""

    def test_rank_paths_adds_weighted_score(self, sample_paths: list[dict]) -> None:
        """Test that ranked paths have weighted_score field."""
        weights = {
            "distance": 0.3,
            "bed_availability": 0.4,
            "specialty_match": 0.2,
            "insurance": 0.1,
        }

        ranked = rank_paths(sample_paths, weights=weights)

        assert len(ranked) == 3
        for path in ranked:
            assert "weighted_score" in path

    def test_rank_paths_sorted_descending(self, sample_paths: list[dict]) -> None:
        """Test that paths are sorted by weighted_score descending."""
        weights = {"distance": 0.25, "bed_availability": 0.25, "specialty_match": 0.25, "insurance": 0.25}

        ranked = rank_paths(sample_paths, weights=weights)

        scores = [p["weighted_score"] for p in ranked]
        assert scores == sorted(scores, reverse=True)

    def test_rank_paths_empty_list(self) -> None:
        """Test ranking empty list."""
        ranked = rank_paths([])
        assert ranked == []

    def test_rank_paths_default_weights(self, sample_paths: list[dict]) -> None:
        """Test ranking with default weights."""
        ranked = rank_paths(sample_paths)

        assert len(ranked) == 3
        for path in ranked:
            assert "weighted_score" in path


class TestPathRanker:
    """Tests for PathRanker class."""

    def test_path_ranker_init(self, sample_graph: MedicalAllianceGraph) -> None:
        """Test PathRanker initialization."""
        weights = {"distance": 0.3, "bed_availability": 0.4, "specialty_match": 0.2, "insurance": 0.1}
        ranker = PathRanker(sample_graph, weights)

        assert ranker.graph == sample_graph
        assert ranker.weights == weights

    def test_path_ranker_default_weights(self, sample_graph: MedicalAllianceGraph) -> None:
        """Test PathRanker with default weights."""
        ranker = PathRanker(sample_graph)

        assert ranker.weights == {
            "distance": 0.3,
            "bed_availability": 0.4,
            "specialty_match": 0.2,
            "insurance": 0.1,
        }

    def test_filter_incompatible(self, sample_graph: MedicalAllianceGraph, sample_paths: list[dict]) -> None:
        """Test PathRanker.filter_incompatible."""
        ranker = PathRanker(sample_graph)
        filtered = ranker.filter_incompatible(sample_paths, require_insurance_compatible=True)

        assert len(filtered) == 2
        for path in filtered:
            assert path["insurance_compatible"] is True

    def test_rank_paths(self, sample_graph: MedicalAllianceGraph, sample_paths: list[dict]) -> None:
        """Test PathRanker.rank_paths."""
        weights = {"distance": 0.3, "bed_availability": 0.4, "specialty_match": 0.2, "insurance": 0.1}
        ranker = PathRanker(sample_graph, weights)
        ranked = ranker.rank_paths(sample_paths)

        assert len(ranked) == 3
        # Check sorted descending
        scores = [p["weighted_score"] for p in ranked]
        assert scores == sorted(scores, reverse=True)

    def test_rank_and_filter(self, sample_graph: MedicalAllianceGraph, sample_paths: list[dict]) -> None:
        """Test combined rank_and_filter method."""
        weights = {"distance": 0.3, "bed_availability": 0.4, "specialty_match": 0.2, "insurance": 0.1}
        ranker = PathRanker(sample_graph, weights)
        result = ranker.rank_and_filter(sample_paths, require_insurance_compatible=True)

        # Should have filtered out incompatible and ranked the rest
        assert len(result) == 2
        for path in result:
            assert path["insurance_compatible"] is True
            assert "weighted_score" in path

    def test_extract_explanation_data(self, sample_graph: MedicalAllianceGraph, sample_paths: list[dict]) -> None:
        """Test extract_explanation_data method."""
        ranker = PathRanker(sample_graph)
        path = sample_paths[0]  # Compatible path with edge_details

        explanation = ranker.extract_explanation_data(path)

        assert "hospital_names" in explanation
        assert "total_distance" in explanation
        assert "total_time" in explanation
        assert "bed_availability_avg" in explanation
        assert "specialty_match_avg" in explanation
        assert "insurance_compatible" in explanation
        assert "advantages" in explanation
        assert "disadvantages" in explanation
        assert "num_hops" in explanation

        # Check values are reasonable
        assert explanation["total_distance"] == 15.0
        assert explanation["total_time"] == 35.0  # 20 + 15
        assert explanation["bed_availability_avg"] == 0.7  # (0.8 + 0.6) / 2
        assert explanation["specialty_match_avg"] == 0.8  # (0.9 + 0.7) / 2
        assert explanation["insurance_compatible"] is True
        assert explanation["num_hops"] == 2

    def test_extract_explanation_data_incompatible(self, sample_graph: MedicalAllianceGraph, sample_paths: list[dict]) -> None:
        """Test extract_explanation_data with incompatible path."""
        ranker = PathRanker(sample_graph)
        path = sample_paths[1]  # Incompatible path

        explanation = ranker.extract_explanation_data(path)

        assert "disadvantages" in explanation
        assert not explanation["insurance_compatible"]

    def test_advantages_disadvantages_logic(self, sample_graph: MedicalAllianceGraph) -> None:
        """Test that advantages and disadvantages are correctly identified."""
        ranker = PathRanker(sample_graph)

        # Create a path with high bed availability
        good_path = {
            "path": ["hospital_001", "hospital_002"],
            "distance_km": 10.0,
            "bed_availability": 0.8,
            "specialty_match": 0.9,
            "insurance_compatible": True,
            "edge_details": [
                {
                    "source": "hospital_001",
                    "target": "hospital_002",
                    "distance_km": 10.0,
                    "bed_availability_score": 0.8,
                    "specialty_match_score": 0.9,
                    "insurance_compatible": True,
                    "transfer_time_estimate": 20.0,
                },
            ],
        }

        explanation = ranker.extract_explanation_data(good_path)

        # Should have bed advantage
        assert any("床位" in adv for adv in explanation["advantages"])
        # Should have specialty advantage
        assert any("专科" in adv for adv in explanation["advantages"])


class TestIntegration:
    """Integration tests for ranking module."""

    def test_full_ranking_pipeline(self, sample_graph: MedicalAllianceGraph, sample_paths: list[dict]) -> None:
        """Test full pipeline: filter then rank."""
        ranker = PathRanker(sample_graph)

        # Filter incompatible
        filtered = ranker.filter_incompatible(sample_paths, require_insurance_compatible=True)
        assert len(filtered) == 2

        # Rank
        weights = {"distance": 0.3, "bed_availability": 0.4, "specialty_match": 0.2, "insurance": 0.1}
        ranked = ranker.rank_paths(filtered, weights)

        # Verify order
        assert len(ranked) == 2
        assert ranked[0]["weighted_score"] >= ranked[1]["weighted_score"]

    def test_all_paths_incompatible(self, sample_graph: MedicalAllianceGraph) -> None:
        """Test when all paths are incompatible."""
        ranker = PathRanker(sample_graph)

        incompatible_paths = [
            {
                "path": ["A", "B"],
                "distance_km": 10.0,
                "bed_availability": 0.5,
                "specialty_match": 0.5,
                "insurance_compatible": False,
                "edge_details": [],
            },
        ]

        filtered = ranker.filter_incompatible(incompatible_paths, require_insurance_compatible=True)
        assert len(filtered) == 0

    def test_weight_sensitivity(self, sample_graph: MedicalAllianceGraph) -> None:
        """Test that different weights produce different rankings."""
        ranker = PathRanker(sample_graph)

        paths = [
            {
                "path": ["A", "B"],
                "distance_km": 5.0,  # Short
                "bed_availability": 0.3,  # Low
                "specialty_match": 0.9,
                "insurance_compatible": True,
                "edge_details": [],
            },
            {
                "path": ["A", "C"],
                "distance_km": 50.0,  # Long
                "bed_availability": 0.9,  # High
                "specialty_match": 0.5,
                "insurance_compatible": True,
                "edge_details": [],
            },
        ]

        # Distance-heavy weights
        weights_distance = {"distance": 0.8, "bed_availability": 0.1, "specialty_match": 0.1, "insurance": 0.0}
        ranked_distance = ranker.rank_paths(paths, weights_distance)

        # Bed-heavy weights
        weights_bed = {"distance": 0.1, "bed_availability": 0.8, "specialty_match": 0.1, "insurance": 0.0}
        ranked_bed = ranker.rank_paths(paths, weights_bed)

        # Different rankings expected
        assert ranked_distance[0]["path"] != ranked_bed[0]["path"]
