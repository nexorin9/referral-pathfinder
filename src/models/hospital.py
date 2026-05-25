"""Hospital and Department data models."""

from pydantic import BaseModel, Field


class Department(BaseModel):
    """Represents a department within a hospital."""

    id: str = Field(..., description="Unique department identifier")
    name: str = Field(..., description="Department name")
    hospital_id: str = Field(..., description="Parent hospital identifier")
    specialties: list[str] = Field(
        default_factory=list, description="List of specialty names"
    )


class Hospital(BaseModel):
    """Represents a hospital in the medical alliance."""

    id: str = Field(..., description="Unique hospital identifier")
    name: str = Field(..., description="Hospital name")
    level: str = Field(
        ..., description="Hospital level (e.g., '三级甲等', '二级', '社区')"
    )
    department_ids: list[str] = Field(
        default_factory=list, description="List of department IDs"
    )
    latitude: float = Field(..., description="Hospital latitude coordinate")
    longitude: float = Field(..., description="Hospital longitude coordinate")
    medical_insurance_area: str = Field(
        ..., description="Medical insurance coverage area"
    )
