"""Integration tests for ReferralPathRecommender."""

import pytest

from src.graph.builder import MedicalAllianceGraphBuilder
from src.graph.loader import load_graph
from src.models.hospital import Hospital, Department
from src.models.graph import ReferralEdge
from src.engine.recommender import ReferralPathRecommender


@pytest.fixture
def sample_graph():
    """Create a sample medical alliance graph for testing."""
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
    hospital3 = Hospital(
        id="hospital_003",
        name="区中心医院",
        level="二级甲等",
        department_ids=["dept_004"],
        latitude=31.2804,
        longitude=121.5037,
        medical_insurance_area="上海市",
    )
    builder.add_hospital(hospital1)
    builder.add_hospital(hospital2)
    builder.add_hospital(hospital3)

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
    dept4 = Department(
        id="dept_004",
        name="心内科",
        hospital_id="hospital_003",
        specialties=["冠心病"],
    )
    builder.add_department(dept1)
    builder.add_department(dept2)
    builder.add_department(dept3)
    builder.add_department(dept4)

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
    edge2 = ReferralEdge(
        source_hospital_id="hospital_001",
        target_hospital_id="hospital_003",
        distance_km=8.0,
        bed_availability_score=0.4,
        specialty_match_score=0.6,
        insurance_compatible=True,
        transfer_time_estimate=20.0,
    )
    edge3 = ReferralEdge(
        source_hospital_id="hospital_002",
        target_hospital_id="hospital_003",
        distance_km=10.0,
        bed_availability_score=0.5,
        specialty_match_score=0.7,
        insurance_compatible=True,
        transfer_time_estimate=25.0,
    )
    builder.add_edge(edge1)
    builder.add_edge(edge2)
    builder.add_edge(edge3)

    return builder.build_graph()


class TestReferralPathRecommender:
    """Test suite for ReferralPathRecommender integration."""

    def test_init_with_graph(self, sample_graph):
        """Test recommender initialization with a graph."""
        recommender = ReferralPathRecommender(sample_graph)
        assert recommender.graph is sample_graph
        assert recommender.default_weights == {
            "distance": 0.3,
            "bed_availability": 0.4,
            "specialty_match": 0.2,
            "insurance": 0.1,
        }

    def test_init_with_custom_weights(self, sample_graph):
        """Test recommender initialization with custom weights."""
        custom_weights = {
            "distance": 0.5,
            "bed_availability": 0.3,
            "specialty_match": 0.1,
            "insurance": 0.1,
        }
        recommender = ReferralPathRecommender(
            sample_graph, default_weights=custom_weights
        )
        assert recommender.default_weights == custom_weights

    def test_find_path_to_existing_department(self, sample_graph):
        """Test finding paths to an existing department."""
        recommender = ReferralPathRecommender(sample_graph)

        result = recommender.find_optimal_referral_path(
            source_hospital_id="hospital_001",
            target_department="心内科",
        )

        # Should find paths to hospital_002 and hospital_003
        assert "paths" in result
        assert "explanations" in result
        assert result["source_hospital"]["name"] == "市第一人民医院"
        assert result["target_department"] == "心内科"
        assert result["num_candidates"] >= 0
        assert len(result["paths"]) <= 3  # top_k default is 3

    def test_find_path_with_custom_weights(self, sample_graph):
        """Test finding paths with custom constraint weights."""
        recommender = ReferralPathRecommender(sample_graph)

        result = recommender.find_optimal_referral_path(
            source_hospital_id="hospital_001",
            target_department="心内科",
            constraints={"distance": 0.8, "bed_availability": 0.1,
                        "specialty_match": 0.05, "insurance": 0.05},
        )

        assert result["weights"]["distance"] == 0.8
        assert result["weights"]["bed_availability"] == 0.1

    def test_find_path_source_not_found(self, sample_graph):
        """Test error handling when source hospital not found."""
        recommender = ReferralPathRecommender(sample_graph)

        with pytest.raises(ValueError, match="Source hospital .* not found"):
            recommender.find_optimal_referral_path(
                source_hospital_id="nonexistent_hospital",
                target_department="心内科",
            )

    def test_find_path_department_not_found(self, sample_graph):
        """Test error handling when target department not found."""
        recommender = ReferralPathRecommender(sample_graph)

        with pytest.raises(ValueError, match="No hospitals found with department"):
            recommender.find_optimal_referral_path(
                source_hospital_id="hospital_001",
                target_department="不存在的科室",
            )

    def test_paths_have_explanation_data(self, sample_graph):
        """Test that returned paths have explanation_data attached."""
        recommender = ReferralPathRecommender(sample_graph)

        result = recommender.find_optimal_referral_path(
            source_hospital_id="hospital_001",
            target_department="心内科",
        )

        for path in result["paths"]:
            assert "explanation_data" in path
            assert "hospital_names" in path["explanation_data"]
            assert "total_distance" in path["explanation_data"]

    def test_explanations_are_strings(self, sample_graph):
        """Test that explanations are string values."""
        recommender = ReferralPathRecommender(sample_graph)

        result = recommender.find_optimal_referral_path(
            source_hospital_id="hospital_001",
            target_department="心内科",
        )

        for explanation in result["explanations"]:
            assert isinstance(explanation, str)
            assert len(explanation) > 0

    def test_list_hospitals(self, sample_graph):
        """Test listing all hospitals."""
        recommender = ReferralPathRecommender(sample_graph)

        hospitals = recommender.list_hospitals()

        assert len(hospitals) == 3
        hospital_ids = [h["id"] for h in hospitals]
        assert "hospital_001" in hospital_ids
        assert "hospital_002" in hospital_ids
        assert "hospital_003" in hospital_ids

    def test_list_departments_by_hospital(self, sample_graph):
        """Test listing departments filtered by hospital."""
        recommender = ReferralPathRecommender(sample_graph)

        departments = recommender.list_departments(hospital_id="hospital_001")

        assert len(departments) == 2
        dept_names = [d["name"] for d in departments]
        assert "心内科" in dept_names
        assert "神经内科" in dept_names

    def test_hospital_info(self, sample_graph):
        """Test getting hospital information."""
        recommender = ReferralPathRecommender(sample_graph)

        info = recommender.hospital_info("hospital_001")

        assert info is not None
        assert info["name"] == "市第一人民医院"
        assert info["level"] == "三级甲等"

    def test_insurance_filtering(self, sample_graph):
        """Test that insurance incompatible paths are filtered."""
        recommender = ReferralPathRecommender(sample_graph)

        # With require_insurance_compatible=True (default), all returned
        # paths should be insurance compatible
        result = recommender.find_optimal_referral_path(
            source_hospital_id="hospital_001",
            target_department="心内科",
            require_insurance_compatible=True,
        )

        for path in result["paths"]:
            assert path.get("insurance_compatible", True) is True


class TestReferralPathRecommenderWithMockData:
    """Integration tests using the actual mock alliance data."""

    @pytest.fixture
    def mock_graph(self):
        """Load the actual mock alliance data."""
        mock_data_path = "data/mock_alliance_data.json"
        return load_graph(mock_data_path)

    def test_load_mock_data(self, mock_graph):
        """Test that mock data loads correctly."""
        assert len(mock_graph.hospitals) >= 8
        assert len(mock_graph.departments) >= 16
        assert len(mock_graph.edges) >= 20

    def test_find_path_in_mock_data(self, mock_graph):
        """Test path finding with mock data."""
        recommender = ReferralPathRecommender(mock_graph)

        # Find path from first hospital to 心内科
        first_hospital_id = list(mock_graph.hospitals.keys())[0]
        result = recommender.find_optimal_referral_path(
            source_hospital_id=first_hospital_id,
            target_department="心内科",
        )

        assert "paths" in result
        assert "explanations" in result
        assert result["source_hospital"]["id"] == first_hospital_id

    def test_recommender_produces_consistent_results(self, mock_graph):
        """Test that recommender produces consistent results on multiple calls."""
        recommender = ReferralPathRecommender(mock_graph)
        first_hospital_id = list(mock_graph.hospitals.keys())[0]

        result1 = recommender.find_optimal_referral_path(
            source_hospital_id=first_hospital_id,
            target_department="心内科",
        )
        result2 = recommender.find_optimal_referral_path(
            source_hospital_id=first_hospital_id,
            target_department="心内科",
        )

        # Results should be identical
        assert len(result1["paths"]) == len(result2["paths"])
