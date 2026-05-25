"""Unit tests for pathfinding algorithms."""

import pytest

from src.algorithms.pathfinding import (
    a_star_search,
    dijkstra_single_constraint,
    haversine_distance,
)
from src.graph.builder import MedicalAllianceGraphBuilder
from src.models.hospital import Hospital, Department
from src.models.graph import ReferralEdge


class TestDijkstraSingleConstraint:
    """Test suite for Dijkstra single constraint pathfinding."""

    @pytest.fixture
    def sample_graph(self) -> MedicalAllianceGraphBuilder:
        """Create a sample graph for testing pathfinding.

        Graph structure:
            hospital_001 -> hospital_002 -> hospital_004
                  |              |
                  v              v
            hospital_003 -> hospital_005
                  |
                  v
            hospital_006 (isolated)
        """
        builder = MedicalAllianceGraphBuilder()

        # Add hospitals
        for i, (hosp_id, lat, lon) in enumerate([
            ("hospital_001", 31.2304, 121.4737),
            ("hospital_002", 31.3204, 121.5737),
            ("hospital_003", 31.2104, 121.4837),
            ("hospital_004", 31.3304, 121.5837),
            ("hospital_005", 31.2204, 121.4937),
            ("hospital_006", 31.4104, 121.6737),  # Isolated
        ]):
            builder.add_hospital(
                Hospital(
                    id=hosp_id,
                    name=f"医院{i+1}",
                    level="三级甲等" if i < 3 else "二级甲等",
                    department_ids=[f"dept_{j}" for j in range(i * 2, i * 2 + 2)],
                    latitude=lat,
                    longitude=lon,
                    medical_insurance_area="上海市",
                )
            )

        # Add edges with known distances
        edges = [
            ("hospital_001", "hospital_002", 10.0, 20.0),
            ("hospital_001", "hospital_003", 5.0, 15.0),
            ("hospital_002", "hospital_004", 8.0, 18.0),
            ("hospital_003", "hospital_005", 6.0, 12.0),
            ("hospital_002", "hospital_005", 12.0, 25.0),  # Alternative path
        ]

        for src, tgt, dist, time_est in edges:
            builder.add_edge(
                ReferralEdge(
                    source_hospital_id=src,
                    target_hospital_id=tgt,
                    distance_km=dist,
                    bed_availability_score=0.7,
                    specialty_match_score=0.8,
                    insurance_compatible=True,
                    transfer_time_estimate=time_est,
                )
            )

        return builder

    def test_dijkstra_direct_path(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test finding shortest path when a direct edge exists."""
        graph = sample_graph.build_graph()

        # Direct path: 001 -> 002
        path, total_weight = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_002", "distance_km"
        )

        assert path == ["hospital_001", "hospital_002"]
        assert total_weight == 10.0

    def test_dijkstra_multi_hop_path(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test finding shortest path through multiple hops."""
        graph = sample_graph.build_graph()

        # Shortest path: 001 -> 003 -> 005 (5 + 6 = 11 km)
        # Alternative: 001 -> 002 -> 005 (10 + 12 = 22 km)
        path, total_weight = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_005", "distance_km"
        )

        assert path == ["hospital_001", "hospital_003", "hospital_005"]
        assert total_weight == 11.0

    def test_dijkstra_no_path_exists(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test when no path exists between source and target."""
        graph = sample_graph.build_graph()

        # hospital_006 is isolated, no edges connect to it
        path, total_weight = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_006", "distance_km"
        )

        assert path is None
        assert total_weight is None

    def test_dijkstra_source_not_found(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test ValueError when source hospital not found."""
        graph = sample_graph.build_graph()

        with pytest.raises(ValueError, match="Source hospital .* not found"):
            dijkstra_single_constraint(graph, "nonexistent", "hospital_002", "distance_km")

    def test_dijkstra_target_not_found(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test ValueError when target hospital not found."""
        graph = sample_graph.build_graph()

        with pytest.raises(ValueError, match="Target hospital .* not found"):
            dijkstra_single_constraint(graph, "hospital_001", "nonexistent", "distance_km")

    def test_dijkstra_invalid_weight_attr(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test ValueError when invalid weight attribute is specified."""
        graph = sample_graph.build_graph()

        with pytest.raises(ValueError, match="Invalid weight_attr"):
            dijkstra_single_constraint(graph, "hospital_001", "hospital_002", "invalid_attr")

    def test_dijkstra_transfer_time_weight(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test Dijkstra using transfer_time_estimate as weight."""
        graph = sample_graph.build_graph()

        # Shortest path by time: 001 -> 003 -> 005 (15 + 12 = 27 min)
        # Alternative: 001 -> 002 -> 005 (20 + 25 = 45 min)
        path, total_weight = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_005", "transfer_time_estimate"
        )

        assert path == ["hospital_001", "hospital_003", "hospital_005"]
        assert total_weight == 27.0

    def test_dijkstra_same_source_target(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test pathfinding when source equals target."""
        graph = sample_graph.build_graph()

        path, total_weight = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_001", "distance_km"
        )

        assert path == ["hospital_001"]
        assert total_weight == 0.0

    def test_dijkstra_longest_path(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test finding path through all connected nodes."""
        graph = sample_graph.build_graph()

        # Path: 001 -> 002 -> 004
        path, total_weight = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_004", "distance_km"
        )

        assert path == ["hospital_001", "hospital_002", "hospital_004"]
        assert total_weight == 18.0  # 10 + 8


class TestHaversineDistance:
    """Test suite for haversine distance calculation."""

    def test_haversine_same_point(self) -> None:
        """Test distance between same point is zero."""
        distance = haversine_distance(31.2304, 121.4737, 31.2304, 121.4737)
        assert distance == 0.0

    def test_haversine_known_distance(self) -> None:
        """Test haversine with known distance between two points.

        Shanghai to Suzhou is approximately 100km.
        """
        # Shanghai (31.2304, 121.4737) to Suzhou (31.2984, 120.5853)
        distance = haversine_distance(31.2304, 121.4737, 31.2984, 120.5853)
        # Should be approximately 84-90 km
        assert 80 < distance < 95

    def test_haversine_symmetry(self) -> None:
        """Test that distance A->B equals B->A."""
        dist1 = haversine_distance(31.2304, 121.4737, 31.3204, 121.5737)
        dist2 = haversine_distance(31.3204, 121.5737, 31.2304, 121.4737)
        assert abs(dist1 - dist2) < 0.001

    def test_haversine_equator_points(self) -> None:
        """Test with points on equator (easy to verify)."""
        # Two points 1 degree apart on equator
        distance = haversine_distance(0.0, 0.0, 0.0, 1.0)
        # At equator, 1 degree longitude ≈ 111 km
        assert 110 < distance < 112


class TestAStarSearch:
    """Test suite for A* pathfinding algorithm."""

    @pytest.fixture
    def sample_graph(self) -> MedicalAllianceGraphBuilder:
        """Create a sample graph for testing A* pathfinding.

        Same graph structure as Dijkstra tests:
            hospital_001 -> hospital_002 -> hospital_004
                  |              |
                  v              v
            hospital_003 -> hospital_005
        """
        builder = MedicalAllianceGraphBuilder()

        # Add hospitals
        for i, (hosp_id, lat, lon) in enumerate([
            ("hospital_001", 31.2304, 121.4737),
            ("hospital_002", 31.3204, 121.5737),
            ("hospital_003", 31.2104, 121.4837),
            ("hospital_004", 31.3304, 121.5837),
            ("hospital_005", 31.2204, 121.4937),
            ("hospital_006", 31.4104, 121.6737),  # Isolated
        ]):
            builder.add_hospital(
                Hospital(
                    id=hosp_id,
                    name=f"医院{i+1}",
                    level="三级甲等" if i < 3 else "二级甲等",
                    department_ids=[f"dept_{j}" for j in range(i * 2, i * 2 + 2)],
                    latitude=lat,
                    longitude=lon,
                    medical_insurance_area="上海市",
                )
            )

        # Add edges with known distances
        edges = [
            ("hospital_001", "hospital_002", 10.0, 20.0),
            ("hospital_001", "hospital_003", 5.0, 15.0),
            ("hospital_002", "hospital_004", 8.0, 18.0),
            ("hospital_003", "hospital_005", 6.0, 12.0),
            ("hospital_002", "hospital_005", 12.0, 25.0),
        ]

        for src, tgt, dist, time_est in edges:
            builder.add_edge(
                ReferralEdge(
                    source_hospital_id=src,
                    target_hospital_id=tgt,
                    distance_km=dist,
                    bed_availability_score=0.7,
                    specialty_match_score=0.8,
                    insurance_compatible=True,
                    transfer_time_estimate=time_est,
                )
            )

        return builder

    def test_a_star_direct_path(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test A* finding shortest direct path."""
        graph = sample_graph.build_graph()

        path, total_cost = a_star_search(
            graph, "hospital_001", "hospital_002"
        )

        assert path == ["hospital_001", "hospital_002"]
        assert total_cost == 10.0

    def test_a_star_multi_hop_path(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test A* finding shortest path through multiple hops."""
        graph = sample_graph.build_graph()

        # Shortest path: 001 -> 003 -> 005 (5 + 6 = 11 km)
        path, total_cost = a_star_search(
            graph, "hospital_001", "hospital_005"
        )

        assert path == ["hospital_001", "hospital_003", "hospital_005"]
        assert total_cost == 11.0

    def test_a_star_no_path_exists(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test A* when no path exists between source and target."""
        graph = sample_graph.build_graph()

        # hospital_006 is isolated
        path, total_cost = a_star_search(
            graph, "hospital_001", "hospital_006"
        )

        assert path is None
        assert total_cost is None

    def test_a_star_consistency_with_dijkstra(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test that A* and Dijkstra return same path and cost."""
        graph = sample_graph.build_graph()

        dijkstra_path, dijkstra_cost = dijkstra_single_constraint(
            graph, "hospital_001", "hospital_005", "distance_km"
        )
        a_star_path, a_star_cost = a_star_search(
            graph, "hospital_001", "hospital_005"
        )

        assert dijkstra_path == a_star_path
        assert dijkstra_cost == a_star_cost

    def test_a_star_source_not_found(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test ValueError when source hospital not found."""
        graph = sample_graph.build_graph()

        with pytest.raises(ValueError, match="Source hospital .* not found"):
            a_star_search(graph, "nonexistent", "hospital_002")

    def test_a_star_target_not_found(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test ValueError when target hospital not found."""
        graph = sample_graph.build_graph()

        with pytest.raises(ValueError, match="Target hospital .* not found"):
            a_star_search(graph, "hospital_001", "nonexistent")

    def test_a_star_custom_heuristic(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test A* with a custom heuristic function."""
        graph = sample_graph.build_graph()

        # Custom heuristic: always return 0 (should find path but may not be optimal without proper heuristic)
        path, cost = a_star_search(
            graph, "hospital_001", "hospital_005",
            heuristic_func=lambda node_id: 0.0
        )

        # With null heuristic, should still find a path
        assert path is not None
        assert cost is not None

    def test_a_star_same_source_target(self, sample_graph: MedicalAllianceGraphBuilder) -> None:
        """Test A* when source equals target."""
        graph = sample_graph.build_graph()

        path, cost = a_star_search(
            graph, "hospital_001", "hospital_001"
        )

        assert path == ["hospital_001"]
        assert cost == 0.0