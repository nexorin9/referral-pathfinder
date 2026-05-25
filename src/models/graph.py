"""Graph data models for medical alliance referral network."""

from pydantic import BaseModel, Field


class ReferralEdge(BaseModel):
    """Represents a referral edge between two hospitals in the medical alliance."""

    source_hospital_id: str = Field(..., description="Source hospital identifier")
    target_hospital_id: str = Field(..., description="Target hospital identifier")
    distance_km: float = Field(..., description="Distance in kilometers between hospitals")
    bed_availability_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Bed availability score (0-1, higher means more available)",
    )
    specialty_match_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Specialty match score (0-1, higher means better match)",
    )
    insurance_compatible: bool = Field(
        default=True, description="Whether the transfer is insurance compatible"
    )
    transfer_time_estimate: float = Field(
        ..., description="Estimated transfer time in minutes"
    )


class MedicalAllianceGraph(BaseModel):
    """Represents the complete medical alliance referral graph."""

    hospitals: dict[str, dict] = Field(
        default_factory=dict, description="Mapping of hospital_id to hospital data"
    )
    departments: dict[str, dict] = Field(
        default_factory=dict, description="Mapping of department_id to department data"
    )
    edges: list[ReferralEdge] = Field(
        default_factory=list, description="List of referral edges"
    )

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "hospitals": {
                    "hospital_001": {
                        "id": "hospital_001",
                        "name": "市第一人民医院",
                        "level": "三级甲等",
                        "latitude": 31.2304,
                        "longitude": 121.4737,
                        "medical_insurance_area": "上海市",
                    }
                },
                "departments": {
                    "dept_001": {
                        "id": "dept_001",
                        "name": "心内科",
                        "hospital_id": "hospital_001",
                        "specialties": ["冠心病", "心律失常"],
                    }
                },
                "edges": [
                    {
                        "source_hospital_id": "hospital_001",
                        "target_hospital_id": "hospital_002",
                        "distance_km": 15.5,
                        "bed_availability_score": 0.7,
                        "specialty_match_score": 0.9,
                        "insurance_compatible": True,
                        "transfer_time_estimate": 30.0,
                    }
                ],
            }
        }
