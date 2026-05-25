"""Output formatters for CLI."""



def format_paths_text(result: dict, explanations: list[str]) -> str:
    """Format paths as human-readable text.

    Args:
        result: Path finding result dictionary.
        explanations: List of natural language explanations.

    Returns:
        Formatted text string.
    """
    lines = []
    paths = result.get("paths", [])
    source_hospital = result.get("source_hospital", {})
    target_department = result.get("target_department", "")
    weights = result.get("weights", {})
    num_candidates = result.get("num_candidates", 0)

    lines.append("\n" + "=" * 60)
    lines.append("转诊路径查询结果")
    lines.append("=" * 60)
    lines.append(f"\n起点医院: {source_hospital.get('name', 'N/A')} [{source_hospital.get('id', 'N/A')}]")
    lines.append(f"目标科室: {target_department}")
    lines.append(f"候选路径: {num_candidates} 条 (已过滤医保不兼容)")
    lines.append(f"\n权重设置: distance={weights.get('distance', 0):.1f}, "
                 f"bed_availability={weights.get('bed_availability', 0):.1f}, "
                 f"specialty_match={weights.get('specialty_match', 0):.1f}, "
                 f"insurance={weights.get('insurance', 0):.1f}")
    lines.append("\n" + "-" * 60)

    if not paths:
        lines.append("\n未找到符合条件的转诊路径。\n")
        return "\n".join(lines)

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_distance = path_result.get("total_distance", 0)
        path_time = path_result.get("total_time", 0)
        weighted_score = path_result.get("weighted_score", 0)
        explanation_data = path_result.get("explanation_data", {})
        explanation = explanations[i - 1] if i - 1 < len(explanations) else ""

        # Build path string
        if path_nodes:
            path_str = " → ".join(path_nodes)
        else:
            path_str = "N/A"

        lines.append(f"\n[推荐 #{i}] (综合得分: {weighted_score:.3f})")
        lines.append(f"  路径: {path_str}")
        lines.append(f"  总距离: {path_distance:.1f} 公里")
        lines.append(f"  预计耗时: {path_time:.0f} 分钟")
        lines.append("  各维度得分:")

        scores = explanation_data.get("scores", {})
        lines.append(f"    - 距离: {scores.get('distance', 'N/A')}")
        lines.append(f"    - 床位可得性: {scores.get('bed_availability', 'N/A')}")
        lines.append(f"    - 专科匹配度: {scores.get('specialty_match', 'N/A')}")
        lines.append(f"    - 医保覆盖: {'是' if scores.get('insurance_compatible') else '否'}")

        if explanation:
            lines.append("\n  推荐理由:")
            for line in explanation.strip().split("\n"):
                lines.append(f"    {line}")

        if i < len(paths):
            lines.append("\n" + "-" * 40)

    lines.append("\n" + "=" * 60 + "\n")
    return "\n".join(lines)


def format_paths_json(result: dict, explanations: list[str]) -> str:
    """Format paths as JSON.

    Args:
        result: Path finding result dictionary.
        explanations: List of natural language explanations.

    Returns:
        JSON string.
    """
    import json

    # Add explanations to paths
    result_copy = dict(result)
    paths = result_copy.get("paths", [])
    for i, path in enumerate(paths):
        if i < len(explanations):
            path["explanation"] = explanations[i]

    return json.dumps(result_copy, ensure_ascii=False, indent=2)


def format_paths_tree(result: dict, explanations: list[str]) -> str:
    """Format paths as ASCII tree diagram.

    Args:
        result: Path finding result dictionary.
        explanations: List of natural language explanations.

    Returns:
        Formatted tree string.
    """
    lines = []
    paths = result.get("paths", [])
    source_hospital = result.get("source_hospital", {})
    target_department = result.get("target_department", "")

    lines.append("\n" + "=" * 60)
    lines.append("转诊路径查询结果")
    lines.append("=" * 60)
    lines.append(f"\n起点: {source_hospital.get('name', 'N/A')}")
    lines.append(f"目标: {target_department}\n")

    if not paths:
        lines.append("  (未找到符合条件的路径)\n")
        return "\n".join(lines)

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_distance = path_result.get("total_distance", 0)
        weighted_score = path_result.get("weighted_score", 0)
        explanation = explanations[i - 1] if i - 1 < len(explanations) else ""

        lines.append(f"推荐 #{i} (得分: {weighted_score:.3f}, {path_distance:.1f}km)")
        if path_nodes:
            for j, node in enumerate(path_nodes):
                is_last = (j == len(path_nodes) - 1)
                prefix = "└── " if is_last else "├── "
                branch = "    " if is_last else "│   "

                if j == 0:
                    lines.append(f"{prefix}【起点】{node}")
                elif j == len(path_nodes) - 1:
                    lines.append(f"{prefix}【终点】{node}")
                else:
                    lines.append(f"{prefix}{node}")

                if j < len(path_nodes) - 1:
                    lines.append(branch)

        if explanation:
            # Truncate long explanations for tree view
            exp_lines = explanation.strip().split("\n")
            for line in exp_lines[:3]:  # Show max 3 lines
                lines.append(f"    → {line}")
            if len(exp_lines) > 3:
                lines.append("    → ...")

        if i < len(paths):
            lines.append("")

    lines.append("\n" + "=" * 60 + "\n")
    return "\n".join(lines)
