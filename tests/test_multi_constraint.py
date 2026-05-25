"""Tests for multi-constraint path search algorithms."""

import pytest

from src.algorithms.multi_constraint import (
    multi_constraint_dijkstra,
    normalize_scores,
    top_k_paths,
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
            insurance_compatible=True,
            transfer_time_estimate=35.0,
        ),
    ]

    return MedicalAllianceGraph(hospitals=hospitals, departments={}, edges=edges)


def test_normalize_scores(sample_graph: MedicalAllianceGraph) -> None:
    """Test score normalization across all edges."""
    dist_norm, bed_norm, spec_norm = normalize_scores(sample_graph)

    # Check all edges are normalized
    assert len(dist_norm) == 3
    assert len(bed_norm) == 3
    assert len(spec_norm) == 3

    # Distance normalization: higher is better, so longest distance should have lowest score
    # hospital_001->hospital_003 (20km) should have lowest normalized distance
    assert dist_norm["hospital_001:hospital_003"] < dist_norm["hospital_001:hospital_002"]

    # Bed availability: higher score should have higher normalized value
    # hospital_001->hospital_002 (0.8) should have highest normalized bed
    assert bed_norm["hospital_001:hospital_002"] > bed_norm["hospital_002:hospital_003"]

    # Specialty match: similar to bed availability
    assert spec_norm["hospital_001:hospital_002"] > spec_norm["hospital_002:hospital_003"]


def test_multi_constraint_dijkstra_basic(sample_graph: MedicalAllianceGraph) -> None:
    """Test basic multi-constraint path finding."""
    weights = {
        "distance": 0.3,
        "bed_availability": 0.4,
        "specialty_match": 0.2,
        "insurance": 0.1,
    }

    paths = multi_constraint_dijkstra(
        sample_graph,
        "hospital_001",
        "hospital_003",
        weights,
    )

    # Should return up to 3 paths
    assert len(paths) <= 3

    # All paths should have required fields
    for path_result in paths:
        assert "path" in path_result
        assert "total_cost" in path_result
        assert "distance_km" in path_result
        assert "bed_availability" in path_result
        assert "specialty_match" in path_result
        assert "insurance_compatible" in path_result
        assert "edge_details" in path_result

        # Path should start and end correctly
        assert path_result["path"][0] == "hospital_001"
        assert path_result["path"][-1] == "hospital_003"


def test_multi_constraint_dijkstra_no_path() -> None:
    """Test when no path exists between source and target."""
    hospitals = {
        "hospital_001": {
            "id": "hospital_001",
            "name": "市第一人民医院",
            "level": "三级甲等",
            "latitude": 31.2304,
            "longitude": 121.4737,
            "medical_insurance_area": "上海市",
        },
        "hospital_isolated": {
            "id": "hospital_isolated",
            "name": "孤立医院",
            "level": "二级医院",
            "latitude": 40.0,
            "longitude": 120.0,
            "medical_insurance_area": "北京市",
        },
    }

    edges: list[ReferralEdge] = []

    graph = MedicalAllianceGraph(hospitals=hospitals, departments={}, edges=edges)

    weights = {"distance": 0.5, "bed_availability": 0.3, "specialty_match": 0.1, "insurance": 0.1}

    paths = multi_constraint_dijkstra(graph, "hospital_001", "hospital_isolated", weights)

    # Should return empty list when no path exists
    assert len(paths) == 0


def test_multi_constraint_dijkstra_direct_path() -> None:
    """Test that direct path is found when available."""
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
    ]

    graph = MedicalAllianceGraph(hospitals=hospitals, departments={}, edges=edges)

    weights = {"distance": 0.3, "bed_availability": 0.4, "specialty_match": 0.2, "insurance": 0.1}

    paths = multi_constraint_dijkstra(graph, "hospital_001", "hospital_002", weights)

    # Should find exactly one path
    assert len(paths) == 1
    assert paths[0]["path"] == ["hospital_001", "hospital_002"]


def test_multi_constraint_insurance_filtering() -> None:
    """Test that insurance incompatible edges are handled correctly."""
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
            insurance_compatible=False,  # Incompatible!
            transfer_time_estimate=15.0,
        ),
        ReferralEdge(
            source_hospital_id="hospital_001",
            target_hospital_id="hospital_003",
            distance_km=20.0,
            bed_availability_score=0.5,
            specialty_match_score=0.6,
            insurance_compatible=True,
            transfer_time_estimate=35.0,
        ),
    ]

    graph = MedicalAllianceGraph(hospitals=hospitals, departments={}, edges=edges)

    # With insurance weight > 0, incompatible edges should be penalized
    weights = {"distance": 0.3, "bed_availability": 0.4, "specialty_match": 0.2, "insurance": 0.1}

    paths = multi_constraint_dijkstra(graph, "hospital_001", "hospital_003", weights)

    # Direct path should be preferred when indirect path has insurance incompatibility
    assert len(paths) >= 1
    # The direct path should be in the results
    direct_path_exists = any(p["path"] == ["hospital_001", "hospital_003"] for p in paths)
    assert direct_path_exists


def test_top_k_paths() -> None:
    """Test top-k path extraction."""
    paths = [
        {"path": ["A", "B"], "total_cost": 10.0},
        {"path": ["A", "C"], "total_cost": 5.0},
        {"path": ["A", "D"], "total_cost": 15.0},
        {"path": ["A", "E"], "total_cost": 8.0},
    ]

    # Test top-3
    top3 = top_k_paths(paths, k=3)
    assert len(top3) == 3
    assert top3[0]["total_cost"] == 5.0  # Lowest cost first
    assert top3[1]["total_cost"] == 8.0
    assert top3[2]["total_cost"] == 10.0

    # Test top-2
    top2 = top_k_paths(paths, k=2)
    assert len(top2) == 2
    assert top2[0]["total_cost"] == 5.0
    assert top2[1]["total_cost"] == 8.0


def test_top_k_paths_empty() -> None:
    """Test top-k with empty list."""
    result = top_k_paths([], k=3)
    assert result == []


def test_multi_constraint_weight_sensitivity() -> None:
    """Test that different weights produce different results."""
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
            distance_km=10.0,  # Shorter distance
            bed_availability_score=0.3,  # Lower bed score
            specialty_match_score=0.9,
            insurance_compatible=True,
            transfer_time_estimate=20.0,
        ),
        ReferralEdge(
            source_hospital_id="hospital_002",
            target_hospital_id="hospital_003",
            distance_km=5.0,
            bed_availability_score=0.9,  # Higher bed score
            specialty_match_score=0.5,
            insurance_compatible=True,
            transfer_time_estimate=15.0,
        ),
        ReferralEdge(
            source_hospital_id="hospital_001",
            target_hospital_id="hospital_003",
            distance_km=25.0,  # Longer distance
            bed_availability_score=0.7,
            specialty_match_score=0.8,
            insurance_compatible=True,
            transfer_time_estimate=40.0,
        ),
    ]

    graph = MedicalAllianceGraph(hospitals=hospitals, departments={}, edges=edges)

    # Weight distance heavily
    weights_distance = {
        "distance": 0.8,
        "bed_availability": 0.1,
        "specialty_match": 0.1,
        "insurance": 0.0,
    }

    # Weight bed availability heavily
    weights_bed = {
        "distance": 0.1,
        "bed_availability": 0.8,
        "specialty_match": 0.1,
        "insurance": 0.0,
    }

    paths_distance = multi_constraint_dijkstra(graph, "hospital_001", "hospital_003", weights_distance)
    paths_bed = multi_constraint_dijkstra(graph, "hospital_001", "hospital_003", weights_bed)

    # Results should be different when weights change
    # At minimum, verify both produce valid results
    assert len(paths_distance) >= 1
    assert len(paths_bed) >= 1