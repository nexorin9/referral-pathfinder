"""CLI main entry point for referral-pathfinder."""

import argparse
import json
import sys
from pathlib import Path

from ..config.settings import load_config
from ..engine.recommender import ReferralPathRecommender
from ..graph.loader import load_graph
from .commands import export_path
from .formatters import (
    format_paths_text,
    format_paths_tree,
)
from .interactive import run_interactive_session
from .rich_output import (
    console,
    create_department_table,
    create_explanation_panel,
    create_hospital_info_panel,
    create_hospital_table,
    create_path_table,
    interactive_select_path,
    print_error,
    print_success,
    print_warning,
)


def parse_weights(weights_str: str | None) -> dict[str, float] | None:
    """Parse weights string like 'distance=0.3,bed_availability=0.4,...'.

    Args:
        weights_str: Comma-separated key=value pairs.

    Returns:
        Dictionary of weights or None if invalid.
    """
    if not weights_str:
        return None

    weights = {}
    try:
        for pair in weights_str.split(","):
            key, value = pair.split("=")
            weights[key.strip()] = float(value.strip())
        return weights
    except (ValueError, TypeError) as e:
        print(f"Error parsing weights: {e}", file=sys.stderr)
        return None


def build_recommender() -> ReferralPathRecommender:
    """Build and return a ReferralPathRecommender instance.

    Returns:
        Configured ReferralPathRecommender instance.
    """
    config = load_config()

    # Load graph data
    data_path = Path("data") / config.mock_data_file
    if not data_path.exists():
        # Try current directory
        data_path = Path(__file__).parent.parent.parent / "data" / config.mock_data_file

    graph = load_graph(str(data_path))

    # Get API key
    api_key = None
    if config.api_provider == "openai":
        api_key = config.openai_api_key
    else:
        api_key = config.anthropic_api_key

    recommender = ReferralPathRecommender(
        graph=graph,
        api_key=api_key,
        model_name=config.model_name,
        default_weights=config.default_weights,
    )
    return recommender


def cmd_list_hospitals(recommender: ReferralPathRecommender, output_format: str = "text", use_rich: bool = False):
    """List all hospitals.

    Args:
        recommender: ReferralPathRecommender instance.
        output_format: Output format (text/json).
        use_rich: Whether to use Rich formatting.
    """
    hospitals = recommender.list_hospitals()

    if output_format == "json":
        print(json.dumps(hospitals, ensure_ascii=False, indent=2))
    elif use_rich:
        if not hospitals:
            print_warning("No hospitals found.")
            return
        table = create_hospital_table(hospitals)
        console.print(table)
        console.print(f"\n[dim]共 {len(hospitals)} 家医院[/dim]")
    else:
        if not hospitals:
            print("No hospitals found.")
            return
        print(f"\n{'='*60}")
        print(f"医联体医院列表 (共 {len(hospitals)} 家)")
        print(f"{'='*60}\n")
        for h in hospitals:
            level_str = {
                "三级甲等": "三甲",
                "三级乙等": "三乙",
                "二级甲等": "二甲",
                "二级乙等": "二乙",
                "社区": "社区",
            }.get(h.get("level", ""), h.get("level", ""))
            print(f"  [{h['id']}] {h['name']} ({level_str})")
            print(f"       科室数: {len(h.get('department_ids', []))}")
            print(f"       位置: {h.get('latitude', 'N/A')}, {h.get('longitude', 'N/A')}")
            print()


def cmd_list_departments(recommender: ReferralPathRecommender, hospital_id: str | None = None, output_format: str = "text", use_rich: bool = False):
    """List departments.

    Args:
        recommender: ReferralPathRecommender instance.
        hospital_id: Optional hospital ID to filter by.
        output_format: Output format (text/json).
        use_rich: Whether to use Rich formatting.
    """
    departments = recommender.list_departments(hospital_id)

    if output_format == "json":
        print(json.dumps(departments, ensure_ascii=False, indent=2))
    elif use_rich:
        if not departments:
            print_warning("No departments found.")
            return

        hospital_name = None
        if hospital_id:
            hospital = recommender.hospital_info(hospital_id)
            hospital_name = hospital.get("name") if hospital else None

        table = create_department_table(departments, hospital_name)
        console.print(table)
        console.print(f"\n[dim]共 {len(departments)} 个科室[/dim]")
    else:
        if not departments:
            print("No departments found.")
            return

        if hospital_id:
            hospital = recommender.hospital_info(hospital_id)
            hospital_name = hospital.get("name", hospital_id) if hospital else hospital_id
            print(f"\n{'='*60}")
            print(f"{hospital_name} 科室列表 (共 {len(departments)} 个)")
            print(f"{'='*60}\n")
        else:
            print(f"\n{'='*60}")
            print(f"全部科室列表 (共 {len(departments)} 个)")
            print(f"{'='*60}\n")

        for d in departments:
            print(f"  [{d['id']}] {d['name']}")
            print(f"       医院: {d.get('hospital_id', 'N/A')}")
            print(f"       专科: {', '.join(d.get('specialties', [])) or 'N/A'}")
            print()


def cmd_hospital_info(recommender: ReferralPathRecommender, hospital_id: str, output_format: str = "text", use_rich: bool = False):
    """Show detailed hospital information.

    Args:
        recommender: ReferralPathRecommender instance.
        hospital_id: Hospital ID.
        output_format: Output format (text/json).
        use_rich: Whether to use Rich formatting.
    """
    hospital = recommender.hospital_info(hospital_id)

    if not hospital:
        print_error(f"Hospital '{hospital_id}' not found.")
        sys.exit(1)

    if output_format == "json":
        print(json.dumps(hospital, ensure_ascii=False, indent=2))
    elif use_rich:
        panel = create_hospital_info_panel(hospital)
        console.print(panel)
        # List departments with rich table
        departments = recommender.list_departments(hospital_id)
        if departments:
            console.print("\n[bold cyan]可转诊科室:[/bold cyan]")
            dept_table = create_department_table(departments)
            console.print(dept_table)
    else:
        print(f"\n{'='*60}")
        print(f"医院详情: {hospital['name']}")
        print(f"{'='*60}\n")
        print(f"  ID: {hospital['id']}")
        print(f"  级别: {hospital.get('level', 'N/A')}")
        print(f"  位置: {hospital.get('latitude', 'N/A')}, {hospital.get('longitude', 'N/A')}")
        print(f"  医保区域: {hospital.get('medical_insurance_area', 'N/A')}")
        print(f"  科室数: {len(hospital.get('department_ids', []))}")

        # List departments
        departments = recommender.list_departments(hospital_id)
        if departments:
            print("\n  可转诊科室:")
            for d in departments:
                print(f"    - {d['name']} ({', '.join(d.get('specialties', [])) or '无专科'})")


def cmd_find_path(
    recommender: ReferralPathRecommender,
    source: str,
    target_department: str,
    weights: dict[str, float] | None = None,
    top_k: int = 3,
    output_format: str = "text",
    use_rich: bool = False,
):
    """Find optimal referral paths.

    Args:
        recommender: ReferralPathRecommender instance.
        source: Source hospital ID.
        target_department: Target department name.
        weights: Optional constraint weights.
        top_k: Number of top paths to return.
        output_format: Output format (text/json/tree).
        use_rich: Whether to use Rich formatting.
    """
    try:
        result = recommender.find_optimal_referral_path(
            source_hospital_id=source,
            target_department=target_department,
            constraints=weights,
            top_k=top_k,
        )
    except ValueError as e:
        print_error(str(e))
        sys.exit(1)

    paths = result.get("paths", [])
    explanations = result.get("explanations", [])

    if output_format == "json":
        # Include explanations in JSON output
        result_with_explanations = dict(result)
        for i, path in enumerate(result_with_explanations.get("paths", [])):
            if i < len(explanations):
                path["explanation"] = explanations[i]
        print(json.dumps(result_with_explanations, ensure_ascii=False, indent=2))
    elif output_format == "tree":
        print(format_paths_tree(result, explanations))
    elif use_rich:
        # Rich interactive output
        if not paths:
            print_warning("未找到符合条件的转诊路径。")
            return

        # Show path table
        table = create_path_table(paths, explanations)
        console.print(table)

        # Interactive selection
        console.print()
        selected = interactive_select_path(paths, explanations)
        if selected is not None:
            console.print()
            explanation = explanations[selected - 1] if selected - 1 < len(explanations) else ""
            if explanation:
                panel = create_explanation_panel(explanation, selected)
                console.print(panel)
            else:
                # Show path details
                path_result = paths[selected - 1]
                path_nodes = path_result.get("path", [])
                console.print(f"[bold cyan]路径 ##{selected}[/bold cyan]: {' → '.join(path_nodes)}")
                console.print(f"[magenta]综合得分: {path_result.get('weighted_score', 0):.3f}[/magenta]")
                console.print(f"[green]总距离: {path_result.get('total_distance', 0):.1f} km[/green]")
                console.print(f"[blue]预计耗时: {path_result.get('total_time', 0):.0f} 分钟[/blue]")
    else:
        print(format_paths_text(result, explanations))


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser.

    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="referral-pathfinder",
        description="患者转诊路径自动规划引擎 - 医联体机构多约束最优路径搜索",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s list-hospitals
  %(prog)s list-hospitals --use-rich
  %(prog)s list-departments
  %(prog)s list-departments --hospital hospital_001
  %(prog)s hospital-info hospital_001
  %(prog)s find-path --source hospital_001 --target-department 心内科
  %(prog)s find-path -s hospital_002 -t 神经内科 -k 5
  %(prog)s find-path -s hospital_001 -t 心内科 --weights distance=0.5,bed_availability=0.3
  %(prog)s find-path -s hospital_001 -t 心内科 --output-format json
  %(prog)s find-path -s hospital_001 -t 心内科 --output-format tree
  %(prog)s find-path -s hospital_001 -t 心内科 --use-rich
        """,
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0",
    )

    # Rich output toggle (global argument, works with any command)
    parser.add_argument(
        "--use-rich",
        action="store_true",
        default=False,
        help="使用 Rich 彩色输出 (默认: 关闭)",
    )
    parser.add_argument(
        "--no-rich",
        action="store_true",
        help="禁用 Rich 彩色输出",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        default=False,
        help="启动交互式查询模式",
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # list-hospitals subcommand
    list_hospitals_parser = subparsers.add_parser(
        "list-hospitals",
        help="列出所有医院",
    )
    list_hospitals_parser.add_argument(
        "--output-format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式 (默认: text)",
    )

    # list-departments subcommand
    list_depts_parser = subparsers.add_parser(
        "list-departments",
        help="列出科室",
    )
    list_depts_parser.add_argument(
        "--hospital",
        "-H",
        help="医院ID (可选，用于筛选某医院的科室)",
    )
    list_depts_parser.add_argument(
        "--output-format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式 (默认: text)",
    )

    # hospital-info subcommand
    hosp_info_parser = subparsers.add_parser(
        "hospital-info",
        help="显示医院详细信息",
    )
    hosp_info_parser.add_argument(
        "hospital_id",
        help="医院ID",
    )
    hosp_info_parser.add_argument(
        "--output-format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="输出格式 (默认: text)",
    )

    # find-path subcommand
    find_path_parser = subparsers.add_parser(
        "find-path",
        help="查找最优转诊路径",
    )
    find_path_parser.add_argument(
        "--source",
        "-s",
        required=True,
        help="起点医院ID",
    )
    find_path_parser.add_argument(
        "--target-department",
        "-t",
        required=True,
        help="目标科室名称 (如: 心内科, 神经内科)",
    )
    find_path_parser.add_argument(
        "--weights",
        "-w",
        help="约束权重，格式: distance=0.3,bed_availability=0.4,specialty_match=0.2,insurance=0.1",
    )
    find_path_parser.add_argument(
        "--top-k",
        "-k",
        type=int,
        default=3,
        help="返回的最优路径数量 (默认: 3)",
    )
    find_path_parser.add_argument(
        "--output-format",
        "-f",
        choices=["text", "json", "tree"],
        default="text",
        help="输出格式 (默认: text)",
    )
    find_path_parser.add_argument(
        "--no-insurance-filter",
        action="store_true",
        help="不过滤医保不兼容路径",
    )

    # export subcommand
    export_parser = subparsers.add_parser(
        "export",
        help="导出转诊路径到文件",
    )
    export_parser.add_argument(
        "--source",
        "-s",
        required=True,
        help="起点医院ID",
    )
    export_parser.add_argument(
        "--target-department",
        "-t",
        required=True,
        help="目标科室名称 (如: 心内科, 神经内科)",
    )
    export_parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="输出文件路径",
    )
    export_parser.add_argument(
        "--format",
        "-f",
        choices=["json", "text", "markdown"],
        default="markdown",
        help="导出格式 (默认: markdown)",
    )
    export_parser.add_argument(
        "--weights",
        "-w",
        help="约束权重，格式: distance=0.3,bed_availability=0.4,specialty_match=0.2,insurance=0.1",
    )
    export_parser.add_argument(
        "--top-k",
        "-k",
        type=int,
        default=3,
        help="返回的最优路径数量 (默认: 3)",
    )

    # Global optional arguments (work with any command)
    parser.add_argument(
        "--data-path",
        help="数据文件路径 (默认: data/mock_alliance_data.json)",
    )

    return parser


def main():
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()

    # If no command specified, show help
    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Build recommender
    try:
        recommender = build_recommender()
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        print("Please ensure data/mock_alliance_data.json exists.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error initializing recommender: {e}", file=sys.stderr)
        sys.exit(1)

    # Execute command
    weights = parse_weights(args.weights) if hasattr(args, "weights") else None

    # Determine whether to use Rich output
    use_rich = False
    if hasattr(args, "use_rich"):
        use_rich = args.use_rich
    if hasattr(args, "no_rich") and args.no_rich:
        use_rich = False

    # Check for interactive mode (can be used with or without a command)
    if hasattr(args, "interactive") and args.interactive:
        run_interactive_session(recommender)
        return

    if args.command == "list-hospitals":
        cmd_list_hospitals(recommender, args.output_format, use_rich)
    elif args.command == "list-departments":
        cmd_list_departments(recommender, args.hospital, args.output_format, use_rich)
    elif args.command == "hospital-info":
        cmd_hospital_info(recommender, args.hospital_id, args.output_format, use_rich)
    elif args.command == "find-path":
        # Handle --no-insurance-filter
        if hasattr(args, "no_insurance_filter") and args.no_insurance_filter:
            # This would need a different approach in the actual call
            pass
        cmd_find_path(
            recommender,
            args.source,
            args.target_department,
            weights,
            args.top_k,
            args.output_format,
            use_rich,
        )
    elif args.command == "export":
        try:
            export_path(
                recommender,
                args.source,
                args.target_department,
                args.output,
                args.format,
                weights,
                args.top_k,
            )
            print_success(f"路径已导出到: {args.output}")
        except Exception as e:
            print_error(f"导出失败: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
