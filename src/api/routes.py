"""API routes for referral-pathfinder FastAPI service."""

import logging

from fastapi import APIRouter, HTTPException, Query, status

from ..config.settings import load_config
from ..engine.recommender import ReferralPathRecommender
from ..graph.loader import load_graph
from .schemas import (
    DepartmentInfo,
    HospitalBase,
    HospitalDetail,
    PathInfo,
    ReferralOptimizeRequest,
    ReferralOptimizeResponse,
)

logger = logging.getLogger("api.routes")

# Global recommender instance (initialized on first request)
_recommender: ReferralPathRecommender | None = None


def get_recommender() -> ReferralPathRecommender:
    """Get or create the global recommender instance.

    Returns:
        ReferralPathRecommender instance.
    """
    global _recommender
    if _recommender is None:
        config = load_config()
        data_path = config.data_dir / config.mock_data_file
        if not data_path.exists():
            data_path = data_path.parent.parent / "data" / config.mock_data_file
        graph = load_graph(str(data_path))

        api_key = None
        if config.api_provider == "openai":
            api_key = config.openai_api_key
        else:
            api_key = config.anthropic_api_key

        _recommender = ReferralPathRecommender(
            graph=graph,
            api_key=api_key,
            model_name=config.model_name,
            default_weights=config.default_weights,
        )
        logger.info("ReferralPathRecommender initialized")
    return _recommender


router = APIRouter(prefix="/api/v1", tags=["转诊路径优化"])


@router.get("/hospitals", response_model=list[HospitalBase])
def list_hospitals():
    """List all hospitals in the medical alliance.

    Returns:
        List of hospital information.
    """
    try:
        recommender = get_recommender()
        hospitals = recommender.list_hospitals()
        return hospitals
    except Exception as e:
        logger.error(f"Error listing hospitals: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list hospitals: {e!s}",
        )


@router.get("/hospitals/{hospital_id}", response_model=HospitalDetail)
def get_hospital(hospital_id: str):
    """Get detailed information about a specific hospital.

    Args:
        hospital_id: Hospital identifier.

    Returns:
        Detailed hospital information including departments.
    """
    try:
        recommender = get_recommender()
        hospital = recommender.hospital_info(hospital_id)
        if not hospital:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Hospital '{hospital_id}' not found",
            )

        # Get departments for this hospital
        departments = recommender.list_departments(hospital_id)
        dept_infos = [
            DepartmentInfo(
                id=d.get("id"),
                name=d.get("name"),
                hospital_id=d.get("hospital_id"),
                specialties=d.get("specialties", []),
            )
            for d in departments
        ]

        return HospitalDetail(
            id=hospital.get("id"),
            name=hospital.get("name"),
            level=hospital.get("level"),
            latitude=hospital.get("latitude"),
            longitude=hospital.get("longitude"),
            medical_insurance_area=hospital.get("medical_insurance_area"),
            department_ids=hospital.get("department_ids", []),
            departments=dept_infos,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting hospital {hospital_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get hospital: {e!s}",
        )


@router.get("/departments", response_model=list[DepartmentInfo])
def list_departments(hospital_id: str | None = Query(default=None)):
    """List departments, optionally filtered by hospital.

    Args:
        hospital_id: Optional hospital ID to filter by.

    Returns:
        List of department information.
    """
    try:
        recommender = get_recommender()
        departments = recommender.list_departments(hospital_id)
        return [
            DepartmentInfo(
                id=d.get("id"),
                name=d.get("name"),
                hospital_id=d.get("hospital_id"),
                specialties=d.get("specialties", []),
            )
            for d in departments
        ]
    except Exception as e:
        logger.error(f"Error listing departments: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list departments: {e!s}",
        )


@router.post("/referral/optimize", response_model=ReferralOptimizeResponse)
def optimize_referral_path(request: ReferralOptimizeRequest):
    """Find optimal referral paths from source hospital to target department.

    Args:
        request: Referral optimization request with constraints.

    Returns:
        List of optimal referral paths with explanations.
    """
    try:
        recommender = get_recommender()

        # Build constraints dict if provided
        constraints = None
        if request.constraints:
            constraints = {
                "distance": request.constraints.distance,
                "bed_availability": request.constraints.bed_availability,
                "specialty_match": request.constraints.specialty_match,
                "insurance": request.constraints.insurance,
            }

        result = recommender.find_optimal_referral_path(
            source_hospital_id=request.source_hospital_id,
            target_department=request.target_department,
            constraints=constraints,
            top_k=request.top_k,
            require_insurance_compatible=request.require_insurance_compatible,
        )

        paths = result.get("paths", [])
        explanations = result.get("explanations", [])

        path_infos = []
        for i, path in enumerate(paths):
            path_info = PathInfo(
                path=path.get("path", []),
                hospital_names=path.get("hospital_names", []),
                weighted_score=path.get("weighted_score", 0.0),
                total_distance=path.get("total_distance", 0.0),
                total_time=path.get("total_time", 0.0),
                bed_availability_score=path.get("bed_availability_score", 0.0),
                specialty_match_score=path.get("specialty_match_score", 0.0),
                insurance_compatible=path.get("insurance_compatible", True),
                explanation=explanations[i] if i < len(explanations) else None,
            )
            path_infos.append(path_info)

        source_hospital = result.get("source_hospital", {})
        source_hospital_base = HospitalBase(
            id=source_hospital.get("id"),
            name=source_hospital.get("name"),
            level=source_hospital.get("level"),
            latitude=source_hospital.get("latitude"),
            longitude=source_hospital.get("longitude"),
            medical_insurance_area=source_hospital.get("medical_insurance_area"),
            department_ids=source_hospital.get("department_ids", []),
        )

        return ReferralOptimizeResponse(
            paths=path_infos,
            source_hospital=source_hospital_base,
            target_department=result.get("target_department", request.target_department),
            weights=result.get("weights", {}),
            num_candidates=result.get("num_candidates", 0),
        )

    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error optimizing referral path: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to optimize path: {e!s}",
        )


@router.get("/referral/constraints")
def list_constraints():
    """List available constraint types and their default weights.

    Returns:
        Dictionary of available constraints with default values.
    """
    from ..config.settings import DEFAULT_CONSTRAINT_WEIGHTS

    return {
        "constraints": list(DEFAULT_CONSTRAINT_WEIGHTS.keys()),
        "defaults": DEFAULT_CONSTRAINT_WEIGHTS,
        "description": {
            "distance": "距离权重（越小表示优先选择近距离）",
            "bed_availability": "床位可得性权重（越大表示优先选择床位充裕）",
            "specialty_match": "专科匹配度权重（越大表示优先选择专科匹配）",
            "insurance": "医保覆盖权重（越大表示优先选择医保可用）",
        },
    }
