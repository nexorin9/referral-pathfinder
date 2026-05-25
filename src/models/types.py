"""Type definitions for constraint weights and edge attributes."""

from enum import Enum
from typing import TypedDict


class EdgeConstraint(str, Enum):
    """Enumeration of edge constraint types."""

    DISTANCE = "distance_km"
    BED_AVAILABILITY = "bed_availability_score"
    SPECIALTY_MATCH = "specialty_match_score"
    INSURANCE = "insurance_compatible"
    TRANSFER_TIME = "transfer_time_estimate"


class ConstraintWeights(TypedDict):
    """Dictionary of constraint weights for multi-constraint pathfinding."""

    distance: float
    bed_availability: float
    specialty_match: float
    insurance: float
