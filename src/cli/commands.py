"""CLI commands including export functionality."""

import json

from ..engine.recommender import ReferralPathRecommender


def export_path(
    recommender: ReferralPathRecommender,
    source: str,
    target_department: str,
    output_path: str,
    output_format: str = "markdown",
    weights: dict[str, float] | None = None,
    top_k: int = 3,
) -> None:
    """Export referral path results to a file.

    Args:
        recommender: ReferralPathRecommender instance.
        source: Source hospital ID.
        target_department: Target department name.
        output_path: Path to output file.
        output_format: Format to export (json/text/markdown).
        weights: Optional constraint weights.
        top_k: Number of top paths to return.
    """
    # Get path results
    result = recommender.find_optimal_referral_path(
        source_hospital_id=source,
        target_department=target_department,
        constraints=weights,
        top_k=top_k,
    )

    paths = result.get("paths", [])
    explanations = result.get("explanations", [])

    # Format based on output format
    if output_format == "json":
        content = to_json(result, explanations)
    elif output_format == "text":
        content = to_text(result, explanations)
    else:  # markdown
        content = to_markdown(result, explanations)

    # Write to file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)


def to_json(result: dict, explanations: list[str]) -> str:
    """Convert result to JSON format.

    Args:
        result: Path finding result dictionary.
        explanations: List of explanation strings.

    Returns:
        JSON formatted string.
    """
    result_copy = dict(result)
    paths = result_copy.get("paths", [])
    for i, path in enumerate(paths):
        if i < len(explanations):
            path["explanation"] = explanations[i]
    return json.dumps(result_copy, ensure_ascii=False, indent=2)


def to_text(result: dict, explanations: list[str]) -> str:
    """Convert result to plain text format.

    Args:
        result: Path finding result dictionary.
        explanations: List of explanation strings.

    Returns:
        Plain text formatted string.
    """
    lines = []
    paths = result.get("paths", [])
    source_hospital = result.get("source_hospital", {})
    target_department = result.get("target_department", "")
    num_candidates = result.get("num_candidates", 0)

    lines.append("=" * 60)
    lines.append("患者转诊路径推荐报告")
    lines.append("=" * 60)
    lines.append(f"\n起点医院: {source_hospital.get('name', 'N/A')} ({source_hospital.get('id', 'N/A')})")
    lines.append(f"目标科室: {target_department}")
    lines.append(f"推荐路径数: {num_candidates}")
    lines.append("\n")

    if not paths:
        lines.append("未找到符合条件的转诊路径。")
        return "\n".join(lines)

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_distance = path_result.get("total_distance", 0)
        path_time = path_result.get("total_time", 0)
        weighted_score = path_result.get("weighted_score", 0)
        explanation_data = path_result.get("explanation_data", {})
        explanation = explanations[i - 1] if i - 1 < len(explanations) else ""

        path_str = " → ".join(path_nodes) if path_nodes else "N/A"

        lines.append("-" * 40)
        lines.append(f"推荐路径 #{i} (综合得分: {weighted_score:.3f})")
        lines.append(f"路径: {path_str}")
        lines.append(f"总距离: {path_distance:.1f} 公里")
        lines.append(f"预计耗时: {path_time:.0f} 分钟")

        scores = explanation_data.get("scores", {})
        lines.append("各维度得分:")
        lines.append(f"  - 距离: {scores.get('distance', 'N/A')}")
        lines.append(f"  - 床位可得性: {scores.get('bed_availability', 'N/A')}")
        lines.append(f"  - 专科匹配度: {scores.get('specialty_match', 'N/A')}")
        lines.append(f"  - 医保覆盖: {'是' if scores.get('insurance_compatible') else '否'}")

        if explanation:
            lines.append("\n推荐理由:")
            for line in explanation.strip().split("\n"):
                lines.append(f"  {line}")

        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)


def to_markdown(result: dict, explanations: list[str]) -> str:
    """Convert result to Markdown format with ASCII art path diagram.

    Args:
        result: Path finding result dictionary.
        explanations: List of explanation strings.

    Returns:
        Markdown formatted string.
    """
    lines = []
    paths = result.get("paths", [])
    source_hospital = result.get("source_hospital", {})
    target_department = result.get("target_department", "")
    num_candidates = result.get("num_candidates", 0)

    lines.append("# 患者转诊路径推荐报告")
    lines.append("")
    lines.append("## 查询信息")
    lines.append("")
    lines.append(f"- **起点医院**: {source_hospital.get('name', 'N/A')} (`{source_hospital.get('id', 'N/A')}`)")
    lines.append(f"- **目标科室**: {target_department}")
    lines.append(f"- **推荐路径数**: {num_candidates}")
    lines.append("")

    if not paths:
        lines.append("> 未找到符合条件的转诊路径。")
        return "\n".join(lines)

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_distance = path_result.get("total_distance", 0)
        path_time = path_result.get("total_time", 0)
        weighted_score = path_result.get("weighted_score", 0)
        explanation_data = path_result.get("explanation_data", {})
        explanation = explanations[i - 1] if i - 1 < len(explanations) else ""

        # Build ASCII art path diagram
        lines.append("---")
        lines.append("")
        lines.append(f"## 推荐路径 #{i}")
        lines.append("")
        lines.append(f"**综合得分**: {weighted_score:.3f}")
        lines.append("")
        lines.append("### 路径图")
        lines.append("")

        # ASCII art path
        if path_nodes:
            path_lines = []
            for j, node in enumerate(path_nodes):
                if j == 0:
                    path_lines.append(f"  ┌── 【起点】{node}")
                elif j == len(path_nodes) - 1:
                    path_lines.append(f"  └── 【终点】{node}")
                else:
                    path_lines.append(f"      ├── {node}")

            lines.append("```")
            lines.append("\n".join(path_lines))
            lines.append("```")
        else:
            lines.append("_路径信息不可用_")

        lines.append("")
        lines.append("### 详细信息")
        lines.append("")
        lines.append("| 指标 | 值 |")
        lines.append("|------|-----|")
        lines.append(f"| 总距离 | {path_distance:.1f} 公里 |")
        lines.append(f"| 预计耗时 | {path_time:.0f} 分钟 |")

        scores = explanation_data.get("scores", {})
        lines.append(f"| 床位可得性 | {scores.get('bed_availability', 'N/A')} |")
        lines.append(f"| 专科匹配度 | {scores.get('specialty_match', 'N/A')} |")
        lines.append(f"| 医保覆盖 | {'是' if scores.get('insurance_compatible') else '否'} |")

        if explanation:
            lines.append("")
            lines.append("### 推荐理由")
            lines.append("")
            lines.append(explanation)
            lines.append("")

    lines.append("")
    lines.append("---")
    lines.append("*本报告由转诊路径自动规划引擎生成*")

    return "\n".join(lines)
