"""Pydantic schemas for API request/response models."""


from pydantic import BaseModel, Field


class HospitalBase(BaseModel):
    """Base hospital schema."""

    id: str
    name: str
    level: str
    latitude: float
    longitude: float
    medical_insurance_area: str
    department_ids: list[str]


class HospitalDetail(HospitalBase):
    """Detailed hospital schema with departments."""

    departments: list["DepartmentInfo"] = Field(default_factory=list)


class DepartmentInfo(BaseModel):
    """Department information schema."""

    id: str
    name: str
    hospital_id: str
    specialties: list[str] = Field(default_factory=list)


class ReferralConstraintWeights(BaseModel):
    """Constraint weights for referral path optimization."""

    distance: float = Field(default=0.3, ge=0.0, le=1.0)
    bed_availability: float = Field(default=0.4, ge=0.0, le=1.0)
    specialty_match: float = Field(default=0.2, ge=0.0, le=1.0)
    insurance: float = Field(default=0.1, ge=0.0, le=1.0)


class ReferralOptimizeRequest(BaseModel):
    """Request body for /referral/optimize endpoint."""

    source_hospital_id: str = Field(..., description="起点医院ID")
    target_department: str = Field(..., description="目标科室名称，如：心内科")
    constraints: ReferralConstraintWeights | None = Field(
        default=None, description="约束权重（可选）"
    )
    top_k: int = Field(default=3, ge=1, le=10, description="返回的最优路径数量")
    require_insurance_compatible: bool = Field(
        default=True, description="是否过滤医保不兼容路径"
    )


class PathNodeInfo(BaseModel):
    """Information about a single node in the path."""

    hospital_id: str
    hospital_name: str
    level: str


class PathInfo(BaseModel):
    """Path information in response."""

    path: list[str] = Field(..., description="路径节点ID列表")
    hospital_names: list[str] = Field(..., description="路径医院名称列表")
    weighted_score: float = Field(..., description="加权综合得分")
    total_distance: float = Field(..., description="总距离（公里）")
    total_time: float = Field(..., description="预计转诊时间（分钟）")
    bed_availability_score: float = Field(..., description="床位可得性得分")
    specialty_match_score: float = Field(..., description="专科匹配得分")
    insurance_compatible: bool = Field(..., description="是否医保兼容")
    explanation: str | None = Field(default=None, description="LLM生成的路经说明")


class ReferralOptimizeResponse(BaseModel):
    """Response for /referral/optimize endpoint."""

    paths: list[PathInfo] = Field(..., description="推荐路径列表")
    source_hospital: HospitalBase = Field(..., description="起点医院信息")
    target_department: str = Field(..., description="目标科室名称")
    weights: dict = Field(..., description="实际使用的约束权重")
    num_candidates: int = Field(..., description="过滤前的候选路径数量")


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: str | None = None
    status_code: int
