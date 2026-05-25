"""Integration tests for FastAPI endpoints using TestClient."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.graph.loader import load_graph
from src.engine.recommender import ReferralPathRecommender


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_graph():
    """Load the actual mock alliance data for integration tests."""
    mock_data_path = Path(__file__).parent.parent / "data" / "mock_alliance_data.json"
    return load_graph(str(mock_data_path))


@pytest.fixture
def first_hospital_id(mock_graph):
    """Get the first hospital ID from mock data."""
    return list(mock_graph.hospitals.keys())[0]


class TestHealthEndpoints:
    """Test health check and root endpoints."""

    def test_health_check(self, client):
        """Test /health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data

    def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "version" in data
        assert data["docs"] == "/docs"
        assert data["openapi"] == "/openapi.json"


class TestHospitalEndpoints:
    """Test /api/v1/hospitals endpoints."""

    def test_list_hospitals(self, client, mock_graph):
        """Test GET /api/v1/hospitals returns hospital list."""
        response = client.get("/api/v1/hospitals")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == len(mock_graph.hospitals)

        # Verify hospital structure
        if data:
            hospital = data[0]
            assert "id" in hospital
            assert "name" in hospital
            assert "level" in hospital
            assert "latitude" in hospital
            assert "longitude" in hospital
            assert "medical_insurance_area" in hospital
            assert "department_ids" in hospital

    def test_get_hospital_success(self, client, first_hospital_id):
        """Test GET /api/v1/hospitals/{id} returns hospital details."""
        response = client.get(f"/api/v1/hospitals/{first_hospital_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == first_hospital_id
        assert "name" in data
        assert "level" in data
        assert "departments" in data
        assert isinstance(data["departments"], list)

    def test_get_hospital_not_found(self, client):
        """Test GET /api/v1/hospitals/{invalid_id} returns 404."""
        response = client.get("/api/v1/hospitals/nonexistent_hospital_xyz")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower() or "not found" in str(data).lower()


class TestDepartmentEndpoints:
    """Test /api/v1/departments endpoints."""

    def test_list_all_departments(self, client, mock_graph):
        """Test GET /api/v1/departments returns all departments."""
        response = client.get("/api/v1/departments")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == len(mock_graph.departments)

    def test_list_departments_by_hospital(self, client, first_hospital_id):
        """Test GET /api/v1/departments?hospital_id= filters correctly."""
        response = client.get(f"/api/v1/departments?hospital_id={first_hospital_id}")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        for dept in data:
            assert dept["hospital_id"] == first_hospital_id

    def test_department_structure(self, client):
        """Test department response has correct structure."""
        response = client.get("/api/v1/departments")
        assert response.status_code == 200
        data = response.json()
        if data:
            dept = data[0]
            assert "id" in dept
            assert "name" in dept
            assert "hospital_id" in dept
            assert "specialties" in dept
            assert isinstance(dept["specialties"], list)


class TestReferralOptimizeEndpoint:
    """Test /api/v1/referral/optimize endpoint."""

    def test_optimize_referral_basic(self, client, first_hospital_id):
        """Test POST /api/v1/referral/optimize with basic request."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "心内科",
            "top_k": 3,
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "paths" in data
        assert "source_hospital" in data
        assert "target_department" in data
        assert "weights" in data
        assert "num_candidates" in data

        assert isinstance(data["paths"], list)
        assert data["target_department"] == "心内科"
        assert data["source_hospital"]["id"] == first_hospital_id

    def test_optimize_referral_with_constraints(self, client, first_hospital_id):
        """Test POST with custom constraint weights."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "心内科",
            "constraints": {
                "distance": 0.5,
                "bed_availability": 0.3,
                "specialty_match": 0.1,
                "insurance": 0.1,
            },
            "top_k": 5,
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 200
        data = response.json()

        # Verify custom weights were used
        assert data["weights"]["distance"] == 0.5
        assert data["weights"]["bed_availability"] == 0.3

    def test_optimize_referral_with_insurance_filter(self, client, first_hospital_id):
        """Test POST with insurance compatibility filter."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "心内科",
            "require_insurance_compatible": True,
            "top_k": 3,
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 200
        data = response.json()

        # All paths should be insurance compatible
        for path in data["paths"]:
            assert path["insurance_compatible"] is True

    def test_optimize_referral_path_structure(self, client, first_hospital_id):
        """Test that returned paths have correct structure."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "心内科",
            "top_k": 3,
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 200
        data = response.json()

        if data["paths"]:
            path = data["paths"][0]
            assert "path" in path
            assert "hospital_names" in path
            assert "weighted_score" in path
            assert "total_distance" in path
            assert "total_time" in path
            assert "bed_availability_score" in path
            assert "specialty_match_score" in path
            assert "insurance_compatible" in path
            assert isinstance(path["path"], list)
            assert isinstance(path["hospital_names"], list)

    def test_optimize_referral_source_not_found(self, client):
        """Test 422 error when source hospital not found."""
        request_body = {
            "source_hospital_id": "nonexistent_hospital_abc123",
            "target_department": "心内科",
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 422

    def test_optimize_referral_department_not_found(self, client, first_hospital_id):
        """Test 422 error when target department not found."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "不存在的科室XYZ",
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 422

    def test_optimize_referral_missing_fields(self, client):
        """Test 422 error when required fields are missing."""
        # Missing source_hospital_id
        response = client.post("/api/v1/referral/optimize", json={"target_department": "心内科"})
        assert response.status_code == 422

        # Missing target_department
        response = client.post(
            "/api/v1/referral/optimize", json={"source_hospital_id": "hospital_001"}
        )
        assert response.status_code == 422

    def test_optimize_referral_invalid_top_k(self, client, first_hospital_id):
        """Test 422 error when top_k is out of range."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "心内科",
            "top_k": 15,  # Max is 10
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 422

    def test_optimize_referral_invalid_constraint_weights(self, client, first_hospital_id):
        """Test 422 error when constraint weights are out of range."""
        request_body = {
            "source_hospital_id": first_hospital_id,
            "target_department": "心内科",
            "constraints": {
                "distance": 1.5,  # Should be 0-1
                "bed_availability": 0.4,
                "specialty_match": 0.2,
                "insurance": 0.1,
            },
        }
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 422


class TestConstraintsEndpoint:
    """Test /api/v1/referral/constraints endpoint."""

    def test_list_constraints(self, client):
        """Test GET /api/v1/referral/constraints returns constraint info."""
        response = client.get("/api/v1/referral/constraints")
        assert response.status_code == 200
        data = response.json()

        assert "constraints" in data
        assert "defaults" in data
        assert "description" in data

        assert isinstance(data["constraints"], list)
        assert len(data["constraints"]) == 4
        assert "distance" in data["constraints"]
        assert "bed_availability" in data["constraints"]
        assert "specialty_match" in data["constraints"]
        assert "insurance" in data["constraints"]

        # Check defaults structure
        assert data["defaults"]["distance"] == 0.3
        assert data["defaults"]["bed_availability"] == 0.4
        assert data["defaults"]["specialty_match"] == 0.2
        assert data["defaults"]["insurance"] == 0.1


class TestErrorHandling:
    """Test error handling across endpoints."""

    def test_invalid_json_body(self, client):
        """Test that invalid JSON returns 422."""
        response = client.post(
            "/api/v1/referral/optimize",
            content=b"not valid json",
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_missing_content_type(self, client, first_hospital_id):
        """Test that requests without Content-Type still work for JSON."""
        request_body = {"source_hospital_id": first_hospital_id, "target_department": "心内科"}
        response = client.post("/api/v1/referral/optimize", json=request_body)
        assert response.status_code == 200
