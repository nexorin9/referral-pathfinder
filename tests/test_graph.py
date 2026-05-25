"""Unit tests for graph builder and query methods."""

import pytest
from pathlib import Path

from src.graph.builder import MedicalAllianceGraphBuilder
from src.graph.queries import GraphQueries
from src.models.hospital import Hospital, Department
from src.models.graph import ReferralEdge


class TestMedicalAllianceGraphBuilder:
    """Test suite for MedicalAllianceGraphBuilder."""

    @pytest.fixture
    def builder(self) -> MedicalAllianceGraphBuilder:
        """Create an empty builder for testing."""
        return MedicalAllianceGraphBuilder()

    @pytest.fixture
    def builder_with_data(self) -> MedicalAllianceGraphBuilder:
        """Create a builder with sample hospitals and edges."""
        builder = MedicalAllianceGraphBuilder()

        # Add hospitals
        hospitals = [
            Hospital(
                id="hosp_001",
                name="上海市第一人民医院",
                level="三级甲等",
                department_ids=["dept_001", "dept_002"],
                latitude=31.2304,
                longitude=121.4737,
                medical_insurance_area="上海市",
            ),
            Hospital(
                id="hosp_002",
                name="上海市第六人民医院",
                level="三级甲等",
                department_ids=["dept_003", "dept_004"],
                latitude=31.3204,
                longitude=121.5737,
                medical_insurance_area="上海市",
            ),
            Hospital(
                id="hosp_003",
                name="徐汇区中心医院",
                level="二级甲等",
                department_ids=["dept_005"],
                latitude=31.2104,
                longitude=121.4837,
                medical_insurance_area="上海市",
            ),
        ]
        for hosp in hospitals:
            builder.add_hospital(hosp)

        # Add departments
        departments = [
            Department(id="dept_001", name="心内科", hospital_id="hosp_001", specialties=["心血管", "介入"]),
            Department(id="dept_002", name="神经内科", hospital_id="hosp_001", specialties=["脑血管", "癫痫"]),
            Department(id="dept_003", name="骨科", hospital_id="hosp_002", specialties=["关节", "脊柱"]),
            Department(id="dept_004", name="肿瘤科", hospital_id="hosp_002", specialties=["化疗", "放疗"]),
            Department(id="dept_005", name="普内科", hospital_id="hosp_003", specialties=["常见病"]),
        ]
        for dept in departments:
            builder.add_department(dept)

        # Add edges
        edges = [
            ReferralEdge(
                source_hospital_id="hosp_001",
                target_hospital_id="hosp_002",
                distance_km=15.0,
                bed_availability_score=0.8,
                specialty_match_score=0.9,
                insurance_compatible=True,
                transfer_time_estimate=30.0,
            ),
            ReferralEdge(
                source_hospital_id="hosp_001",
                target_hospital_id="hosp_003",
                distance_km=5.0,
                bed_availability_score=0.6,
                specialty_match_score=0.7,
                insurance_compatible=True,
                transfer_time_estimate=15.0,
            ),
            ReferralEdge(
                source_hospital_id="hosp_003",
                target_hospital_id="hosp_002",
                distance_km=12.0,
                bed_availability_score=0.75,
                specialty_match_score=0.85,
                insurance_compatible=True,
                transfer_time_estimate=25.0,
            ),
        ]
        for edge in edges:
            builder.add_edge(edge)

        return builder

    def test_builder_empty_init(self, builder: MedicalAllianceGraphBuilder) -> None:
        """Test that new builder starts empty."""
        graph = builder.build_graph()
        assert len(graph.hospitals) == 0
        assert len(graph.departments) == 0
        assert len(graph.edges) == 0

    def test_add_hospital(
        self, builder: MedicalAllianceGraphBuilder
    ) -> None:
        """Test adding a single hospital."""
        hosp = Hospital(
            id="test_hosp",
            name="测试医院",
            level="三级甲等",
            department_ids=["dept_1"],
            latitude=31.0,
            longitude=121.0,
            medical_insurance_area="上海市",
        )
        builder.add_hospital(hosp)
        graph = builder.build_graph()

        assert "test_hosp" in graph.hospitals
        assert graph.hospitals["test_hosp"]["name"] == "测试医院"

    def test_add_department(
        self, builder: MedicalAllianceGraphBuilder
    ) -> None:
        """Test adding a single department."""
        dept = Department(
            id="test_dept",
            name="测试科室",
            hospital_id="hosp_001",
            specialties=["测试专长"],
        )
        builder.add_department(dept)
        graph = builder.build_graph()

        assert "test_dept" in graph.departments
        assert graph.departments["test_dept"]["name"] == "测试科室"

    def test_add_edge(self, builder: MedicalAllianceGraphBuilder) -> None:
        """Test adding a referral edge."""
        hosp1 = Hospital(
            id="h1",
            name="医院1",
            level="三级",
            department_ids=[],
            latitude=31.0,
            longitude=121.0,
            medical_insurance_area="上海市",
        )
        hosp2 = Hospital(
            id="h2",
            name="医院2",
            level="二级",
            department_ids=[],
            latitude=31.1,
            longitude=121.1,
            medical_insurance_area="上海市",
        )
        builder.add_hospital(hosp1)
        builder.add_hospital(hosp2)

        edge = ReferralEdge(
            source_hospital_id="h1",
            target_hospital_id="h2",
            distance_km=10.0,
            bed_availability_score=0.8,
            specialty_match_score=0.9,
            insurance_compatible=True,
            transfer_time_estimate=20.0,
        )
        builder.add_edge(edge)
        graph = builder.build_graph()

        assert len(graph.edges) == 1
        assert graph.edges[0].source_hospital_id == "h1"
        assert graph.edges[0].target_hospital_id == "h2"

    def test_method_chaining(
        self, builder: MedicalAllianceGraphBuilder
    ) -> None:
        """Test that builder methods support chaining."""
        hosp = Hospital(
            id="chaining_test",
            name="链式测试医院",
            level="三级甲等",
            department_ids=[],
            latitude=31.0,
            longitude=121.0,
            medical_insurance_area="上海市",
        )
        result = builder.add_hospital(hosp)
        assert result is builder

    def test_get_hospital(
        self, builder_with_data: MedicalAllianceGraphBuilder
    ) -> None:
        """Test retrieving a hospital by ID."""
        hosp = builder_with_data.get_hospital("hosp_001")
        assert hosp is not None
        assert hosp.name == "上海市第一人民医院"

    def test_get_hospital_not_found(
        self, builder_with_data: MedicalAllianceGraphBuilder
    ) -> None:
        """Test retrieving a non-existent hospital returns None."""
        hosp = builder_with_data.get_hospital("nonexistent")
        assert hosp is None

    def test_get_department(
        self, builder_with_data: MedicalAllianceGraphBuilder
    ) -> None:
        """Test retrieving a department by ID."""
        dept = builder_with_data.get_department("dept_001")
        assert dept is not None
        assert dept.name == "心内科"

    def test_get_edges_from(
        self, builder_with_data: MedicalAllianceGraphBuilder
    ) -> None:
        """Test getting outgoing edges from a hospital."""
        edges = builder_with_data.get_edges_from("hosp_001")
        assert len(edges) == 2
        target_ids = {e.target_hospital_id for e in edges}
        assert target_ids == {"hosp_002", "hosp_003"}

    def test_get_edges_to(
        self, builder_with_data: MedicalAllianceGraphBuilder
    ) -> None:
        """Test getting incoming edges to a hospital."""
        edges = builder_with_data.get_edges_to("hosp_002")
        assert len(edges) == 2
        source_ids = {e.source_hospital_id for e in edges}
        assert source_ids == {"hosp_001", "hosp_003"}

    def test_build_graph_maintains_data(
        self, builder_with_data: MedicalAllianceGraphBuilder
    ) -> None:
        """Test that build_graph returns correct data structure."""
        graph = builder_with_data.build_graph()

        assert len(graph.hospitals) == 3
        assert len(graph.departments) == 5
        assert len(graph.edges) == 3


class TestGraphQueries:
    """Test suite for GraphQueries."""

    @pytest.fixture
    def graph_queries(self) -> GraphQueries:
        """Create GraphQueries with sample data."""
        builder = MedicalAllianceGraphBuilder()

        hospitals = [
            Hospital(
                id="hosp_001",
                name="上海市第一人民医院",
                level="三级甲等",
                department_ids=["dept_001", "dept_002"],
                latitude=31.2304,
                longitude=121.4737,
                medical_insurance_area="上海市",
            ),
            Hospital(
                id="hosp_002",
                name="上海市第六人民医院",
                level="三级甲等",
                department_ids=["dept_003"],
                latitude=31.3204,
                longitude=121.5737,
                medical_insurance_area="上海市",
            ),
            Hospital(
                id="hosp_003",
                name="社区医院",
                level="社区",
                department_ids=["dept_004"],
                latitude=31.2104,
                longitude=121.4837,
                medical_insurance_area="上海市",
            ),
        ]
        for hosp in hospitals:
            builder.add_hospital(hosp)

        departments = [
            Department(id="dept_001", name="心内科", hospital_id="hosp_001", specialties=["心血管"]),
            Department(id="dept_002", name="神经内科", hospital_id="hosp_001", specialties=["脑血管"]),
            Department(id="dept_003", name="骨科", hospital_id="hosp_002", specialties=["关节"]),
            Department(id="dept_004", name="全科", hospital_id="hosp_003", specialties=["常见病"]),
        ]
        for dept in departments:
            builder.add_department(dept)

        edges = [
            ReferralEdge(
                source_hospital_id="hosp_001",
                target_hospital_id="hosp_002",
                distance_km=15.0,
                bed_availability_score=0.8,
                specialty_match_score=0.9,
                insurance_compatible=True,
                transfer_time_estimate=30.0,
            ),
            ReferralEdge(
                source_hospital_id="hosp_001",
                target_hospital_id="hosp_003",
                distance_km=5.0,
                bed_availability_score=0.6,
                specialty_match_score=0.7,
                insurance_compatible=True,
                transfer_time_estimate=15.0,
            ),
        ]
        for edge in edges:
            builder.add_edge(edge)

        graph = builder.build_graph()
        return GraphQueries(graph)

    def test_get_hospital_by_id(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting hospital data by ID."""
        hosp = graph_queries.get_hospital_by_id("hosp_001")
        assert hosp is not None
        assert hosp["name"] == "上海市第一人民医院"
        assert hosp["level"] == "三级甲等"

    def test_get_hospital_by_id_not_found(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting non-existent hospital returns None."""
        hosp = graph_queries.get_hospital_by_id("nonexistent")
        assert hosp is None

    def test_get_department_by_id(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting department data by ID."""
        dept = graph_queries.get_department_by_id("dept_001")
        assert dept is not None
        assert dept["name"] == "心内科"

    def test_get_referral_edges_from(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting outgoing referral edges."""
        edges = graph_queries.get_referral_edges_from("hosp_001")
        assert len(edges) == 2

    def test_get_referral_edges_to(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting incoming referral edges."""
        edges = graph_queries.get_referral_edges_to("hosp_002")
        assert len(edges) == 1
        assert edges[0].source_hospital_id == "hosp_001"

    def test_get_reachable_hospitals(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting all reachable hospitals from a source."""
        reachable = graph_queries.get_reachable_hospitals("hosp_001")
        assert set(reachable) == {"hosp_002", "hosp_003"}

    def test_get_hospitals_by_level(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test filtering hospitals by level."""
        level3 = graph_queries.get_hospitals_by_level("三级甲等")
        assert len(level3) == 2

        community = graph_queries.get_hospitals_by_level("社区")
        assert len(community) == 1
        assert community[0]["name"] == "社区医院"

    def test_get_departments_by_hospital(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting all departments for a hospital."""
        depts = graph_queries.get_departments_by_hospital("hosp_001")
        assert len(depts) == 2
        dept_names = {d["name"] for d in depts}
        assert dept_names == {"心内科", "神经内科"}

    def test_get_departments_by_specialty(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test getting departments by specialty."""
        cardiovascular = graph_queries.get_departments_by_specialty("心血管")
        assert len(cardiovascular) == 1
        assert cardiovascular[0]["name"] == "心内科"

    def test_hospital_has_department(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test checking if hospital has a specific department."""
        assert graph_queries.hospital_has_department("hosp_001", "心内科") is True
        assert graph_queries.hospital_has_department("hosp_001", "骨科") is False
        assert graph_queries.hospital_has_department("nonexistent", "心内科") is False

    def test_hospital_has_department_case_sensitive(
        self, graph_queries: GraphQueries
    ) -> None:
        """Test that department name matching is case-sensitive."""
        assert graph_queries.hospital_has_department("hosp_001", "心内科") is True
        assert graph_queries.hospital_has_department("hosp_001", "心内") is False