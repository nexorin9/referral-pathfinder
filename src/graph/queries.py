"""Graph query methods for the medical alliance referral network."""


from ..models.graph import MedicalAllianceGraph, ReferralEdge


class GraphQueries:
    """Provides query methods for MedicalAllianceGraph."""

    def __init__(self, graph: MedicalAllianceGraph) -> None:
        """Initialize with a graph.

        Args:
            graph: MedicalAllianceGraph instance to query.
        """
        self._graph = graph

    def get_hospital_by_id(self, hospital_id: str) -> dict | None:
        """Get hospital data by ID.

        Args:
            hospital_id: Hospital identifier.

        Returns:
            Hospital data dict or None if not found.
        """
        return self._graph.hospitals.get(hospital_id)

    def get_department_by_id(self, department_id: str) -> dict | None:
        """Get department data by ID.

        Args:
            department_id: Department identifier.

        Returns:
            Department data dict or None if not found.
        """
        return self._graph.departments.get(department_id)

    def get_referral_edges_from(self, hospital_id: str) -> list[ReferralEdge]:
        """Get all outgoing referral edges from a hospital.

        Args:
            hospital_id: Source hospital identifier.

        Returns:
            List of ReferralEdge objects.
        """
        return [e for e in self._graph.edges if e.source_hospital_id == hospital_id]

    def get_referral_edges_to(self, hospital_id: str) -> list[ReferralEdge]:
        """Get all incoming referral edges to a hospital.

        Args:
            hospital_id: Target hospital identifier.

        Returns:
            List of ReferralEdge objects.
        """
        return [e for e in self._graph.edges if e.target_hospital_id == hospital_id]

    def get_reachable_hospitals(self, hospital_id: str) -> list[str]:
        """Get all hospital IDs reachable from a given hospital.

        Args:
            hospital_id: Source hospital identifier.

        Returns:
            List of reachable hospital IDs.
        """
        edges = self.get_referral_edges_from(hospital_id)
        return list(set(e.target_hospital_id for e in edges))

    def get_hospitals_by_level(self, level: str) -> list[dict]:
        """Get all hospitals of a specific level.

        Args:
            level: Hospital level (e.g., '三级甲等', '二级', '社区').

        Returns:
            List of hospital data dicts.
        """
        return [
            hosp for hosp in self._graph.hospitals.values()
            if hosp.get("level") == level
        ]

    def get_departments_by_hospital(self, hospital_id: str) -> list[dict]:
        """Get all departments belonging to a hospital.

        Args:
            hospital_id: Hospital identifier.

        Returns:
            List of department data dicts.
        """
        return [
            dept for dept in self._graph.departments.values()
            if dept.get("hospital_id") == hospital_id
        ]

    def get_departments_by_specialty(self, specialty: str) -> list[dict]:
        """Get all departments that have a specific specialty.

        Args:
            specialty: Specialty name to search for.

        Returns:
            List of department data dicts matching the specialty.
        """
        return [
            dept for dept in self._graph.departments.values()
            if specialty in dept.get("specialties", [])
        ]

    def hospital_has_department(self, hospital_id: str, department_name: str) -> bool:
        """Check if a hospital has a department by name.

        Args:
            hospital_id: Hospital identifier.
            department_name: Department name to search for.

        Returns:
            True if hospital has the department, False otherwise.
        """
        hospital = self.get_hospital_by_id(hospital_id)
        if not hospital:
            return False

        dept_ids = hospital.get("department_ids", [])
        for dept_id in dept_ids:
            dept = self.get_department_by_id(dept_id)
            if dept and dept.get("name") == department_name:
                return True
        return False
