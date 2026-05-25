"""Unit tests for graph loader."""

import json
import tempfile
from pathlib import Path

import pytest

from src.graph.loader import save_graph, load_graph
from src.graph.builder import MedicalAllianceGraphBuilder
from src.models.hospital import Hospital, Department
from src.models.graph import ReferralEdge


class TestGraphLoader:
    """Test suite for graph serialization and loading."""

    @pytest.fixture
    def sample_graph_builder(self) -> MedicalAllianceGraphBuilder:
        """Create a sample graph builder with test data."""
        builder = MedicalAllianceGraphBuilder()

        # Add hospitals
        hospital1 = Hospital(
            id="hospital_001",
            name="市第一人民医院",
            level="三级甲等",
            department_ids=["dept_001", "dept_002"],
            latitude=31.2304,
            longitude=121.4737,
            medical_insurance_area="上海市",
        )
        hospital2 = Hospital(
            id="hospital_002",
            name="市第二人民医院",
            level="三级乙等",
            department_ids=["dept_003"],
            latitude=31.3204,
            longitude=121.5737,
            medical_insurance_area="上海市",
        )
        builder.add_hospital(hospital1)
        builder.add_hospital(hospital2)

        # Add departments
        dept1 = Department(
            id="dept_001",
            name="心内科",
            hospital_id="hospital_001",
            specialties=["冠心病", "心律失常"],
        )
        dept2 = Department(
            id="dept_002",
            name="神经内科",
            hospital_id="hospital_001",
            specialties=["脑卒中", "癫痫"],
        )
        dept3 = Department(
            id="dept_003",
            name="心内科",
            hospital_id="hospital_002",
            specialties=["冠心病"],
        )
        builder.add_department(dept1)
        builder.add_department(dept2)
        builder.add_department(dept3)

        # Add edges
        edge1 = ReferralEdge(
            source_hospital_id="hospital_001",
            target_hospital_id="hospital_002",
            distance_km=15.5,
            bed_availability_score=0.7,
            specialty_match_score=0.9,
            insurance_compatible=True,
            transfer_time_estimate=30.0,
        )
        builder.add_edge(edge1)

        return builder

    def test_save_and_load_graph(self, sample_graph_builder: MedicalAllianceGraphBuilder) -> None:
        """Test that graph can be saved and loaded correctly."""
        graph = sample_graph_builder.build_graph()

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            temp_path = Path(f.name)

        try:
            # Save graph
            save_graph(graph, temp_path)

            # Load graph
            loaded_graph = load_graph(temp_path)

            # Verify hospitals count
            assert len(loaded_graph.hospitals) == 2

            # Verify departments count
            assert len(loaded_graph.departments) == 3

            # Verify edges count
            assert len(loaded_graph.edges) == 1

            # Verify hospital data integrity
            assert loaded_graph.hospitals["hospital_001"]["name"] == "市第一人民医院"
            assert loaded_graph.hospitals["hospital_001"]["level"] == "三级甲等"
            assert loaded_graph.hospitals["hospital_002"]["medical_insurance_area"] == "上海市"

            # Verify department data integrity
            assert loaded_graph.departments["dept_001"]["name"] == "心内科"
            assert loaded_graph.departments["dept_001"]["specialties"] == ["冠心病", "心律失常"]

            # Verify edge data integrity
            loaded_edge = loaded_graph.edges[0]
            assert loaded_edge.source_hospital_id == "hospital_001"
            assert loaded_edge.target_hospital_id == "hospital_002"
            assert loaded_edge.distance_km == 15.5
            assert loaded_edge.bed_availability_score == 0.7
            assert loaded_edge.specialty_match_score == 0.9
            assert loaded_edge.insurance_compatible is True
            assert loaded_edge.transfer_time_estimate == 30.0
        finally:
            # Cleanup
            if temp_path.exists():
                temp_path.unlink()

    def test_load_from_mock_data(self) -> None:
        """Test loading from the actual mock alliance data file."""
        mock_data_path = Path("data/mock_alliance_data.json")

        if not mock_data_path.exists():
            pytest.skip("Mock data file not found")

        loaded_graph = load_graph(mock_data_path)

        # Verify basic data integrity
        assert len(loaded_graph.hospitals) >= 8, "Should have at least 8 hospitals"
        assert len(loaded_graph.departments) >= 16, "Should have at least 16 departments (2-4 per hospital)"
        assert len(loaded_graph.edges) >= 20, "Should have at least 20 referral edges"

        # Verify all edges have valid hospital references
        hospital_ids = set(loaded_graph.hospitals.keys())
        for edge in loaded_graph.edges:
            assert edge.source_hospital_id in hospital_ids, f"Source hospital {edge.source_hospital_id} not found"
            assert edge.target_hospital_id in hospital_ids, f"Target hospital {edge.target_hospital_id} not found"

        # Verify each hospital has required fields
        for hosp_id, hosp_data in loaded_graph.hospitals.items():
            assert "name" in hosp_data
            assert "level" in hosp_data
            assert "latitude" in hosp_data
            assert "longitude" in hosp_data
            assert "medical_insurance_area" in hosp_data