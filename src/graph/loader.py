"""Graph serialization and loading utilities."""

import json
from pathlib import Path

from ..models.graph import MedicalAllianceGraph, ReferralEdge


def save_graph(graph: MedicalAllianceGraph, json_path: str | Path) -> None:
    """Save the medical alliance graph to a JSON file.

    Args:
        graph: MedicalAllianceGraph instance to save.
        json_path: Path to save the JSON file.
    """
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(graph.model_dump(), f, ensure_ascii=False, indent=2)


def load_graph(json_path: str | Path) -> MedicalAllianceGraph:
    """Load the medical alliance graph from a JSON file.

    Args:
        json_path: Path to the JSON data file.

    Returns:
        MedicalAllianceGraph instance.
    """
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    return MedicalAllianceGraph(
        hospitals=data.get("hospitals", {}),
        departments=data.get("departments", {}),
        edges=[ReferralEdge(**edge) for edge in data.get("edges", [])],
    )
