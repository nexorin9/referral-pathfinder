"""Medical Alliance Graph Builder - constructs graph from mock data."""

import json
from pathlib import Path

from ..models.graph import MedicalAllianceGraph, ReferralEdge
from ..models.hospital import Department, Hospital


class MedicalAllianceGraphBuilder:
    """Builds MedicalAllianceGraph from raw data sources."""

    def __init__(self) -> None:
        """Initialize the builder with empty graph."""
        self._hospitals: dict[str, Hospital] = {}
        self._departments: dict[str, Department] = {}
        self._edges: list[ReferralEdge] = []

    def add_hospital(self, hospital: Hospital) -> "MedicalAllianceGraphBuilder":
        """Add a hospital to the graph.

        Args:
            hospital: Hospital instance to add.

        Returns:
            Self for method chaining.
        """
        self._hospitals[hospital.id] = hospital
        return self

    def add_department(self, department: Department) -> "MedicalAllianceGraphBuilder":
        """Add a department to the graph.

        Args:
            department: Department instance to add.

        Returns:
            Self for method chaining.
        """
        self._departments[department.id] = department
        return self

    def add_edge(self, edge: ReferralEdge) -> "MedicalAllianceGraphBuilder":
        """Add a referral edge to the graph.

        Args:
            edge: ReferralEdge instance to add.

        Returns:
            Self for method chaining.
        """
        self._edges.append(edge)
        return self

    def load_from_json(self, json_path: str | Path) -> "MedicalAllianceGraphBuilder":
        """Load graph data from a JSON file.

        Args:
            json_path: Path to the JSON data file.

        Returns:
            Self for method chaining.
        """
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)

        # Load hospitals
        for hosp_id, hosp_data in data.get("hospitals", {}).items():
            hospital = Hospital(
                id=hosp_data["id"],
                name=hosp_data["name"],
                level=hosp_data["level"],
                department_ids=hosp_data.get("department_ids", []),
                latitude=hosp_data["latitude"],
                longitude=hosp_data["longitude"],
                medical_insurance_area=hosp_data["medical_insurance_area"],
            )
            self.add_hospital(hospital)

        # Load departments
        for dept_id, dept_data in data.get("departments", {}).items():
            department = Department(
                id=dept_data["id"],
                name=dept_data["name"],
                hospital_id=dept_data["hospital_id"],
                specialties=dept_data.get("specialties", []),
            )
            self.add_department(department)

        # Load edges
        for edge_data in data.get("edges", []):
            edge = ReferralEdge(
                source_hospital_id=edge_data["source_hospital_id"],
                target_hospital_id=edge_data["target_hospital_id"],
                distance_km=edge_data["distance_km"],
                bed_availability_score=edge_data["bed_availability_score"],
                specialty_match_score=edge_data["specialty_match_score"],
                insurance_compatible=edge_data["insurance_compatible"],
                transfer_time_estimate=edge_data["transfer_time_estimate"],
            )
            self.add_edge(edge)

        return self

    def build_graph(self) -> MedicalAllianceGraph:
        """Build the MedicalAllianceGraph from accumulated data.

        Returns:
            MedicalAllianceGraph instance with all hospitals, departments, and edges.
        """
        # Convert to dict format for MedicalAllianceGraph
        hospitals_dict = {
            hosp_id: hosp.model_dump() for hosp_id, hosp in self._hospitals.items()
        }
        departments_dict = {
            dept_id: dept.model_dump() for dept_id, dept in self._departments.items()
        }

        return MedicalAllianceGraph(
            hospitals=hospitals_dict,
            departments=departments_dict,
            edges=self._edges,
        )

    def get_hospital(self, hospital_id: str) -> Hospital | None:
        """Get a hospital by ID.

        Args:
            hospital_id: Hospital identifier.

        Returns:
            Hospital instance or None if not found.
        """
        return self._hospitals.get(hospital_id)

    def get_department(self, department_id: str) -> Department | None:
        """Get a department by ID.

        Args:
            department_id: Department identifier.

        Returns:
            Department instance or None if not found.
        """
        return self._departments.get(department_id)

    def get_edges_from(self, hospital_id: str) -> list[ReferralEdge]:
        """Get all outgoing edges from a hospital.

        Args:
            hospital_id: Source hospital identifier.

        Returns:
            List of ReferralEdge objects.
        """
        return [e for e in self._edges if e.source_hospital_id == hospital_id]

    def get_edges_to(self, hospital_id: str) -> list[ReferralEdge]:
        """Get all incoming edges to a hospital.

        Args:
            hospital_id: Target hospital identifier.

        Returns:
            List of ReferralEdge objects.
        """
        return [e for e in self._edges if e.target_hospital_id == hospital_id]
