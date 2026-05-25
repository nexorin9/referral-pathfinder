"""Rich output formatters for CLI."""


from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.prompt import Prompt
from rich.table import Table
from rich.tree import Tree

console = Console()


def create_path_table(paths: list, explanations: list[str]) -> Table:
    """Create a Rich table for displaying paths.

    Args:
        paths: List of path result dictionaries.
        explanations: List of explanation strings.

    Returns:
        Rich Table object.
    """
    table = Table(
        title="[bold cyan]转诊路径推荐结果[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
        border_style="cyan",
        show_lines=True,
        pad_edge=False,
    )

    table.add_column("排名", style="bold yellow", width=6, justify="center")
    table.add_column("路径", style="cyan", min_width=30)
    table.add_column("距离(km)", style="green", width=10, justify="right")
    table.add_column("耗时(分钟)", style="blue", width=10, justify="right")
    table.add_column("综合得分", style="bold magenta", width=10, justify="right")
    table.add_column("床位指数", style="white", width=8, justify="right")
    table.add_column("专科匹配", style="white", width=8, justify="right")

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_str = " → ".join(path_nodes) if path_nodes else "N/A"
        path_distance = path_result.get("total_distance", 0)
        path_time = path_result.get("total_time", 0)
        weighted_score = path_result.get("weighted_score", 0)
        explanation_data = path_result.get("explanation_data", {})
        scores = explanation_data.get("scores", {})

        # Truncate path string if too long
        if len(path_str) > 35:
            path_str = path_str[:32] + "..."

        # Format scores
        bed_score = scores.get("bed_availability", "N/A")
        specialty_score = scores.get("specialty_match", "N/A")

        bed_str = f"{bed_score:.2f}" if isinstance(bed_score, (int, float)) else str(bed_score)
        specialty_str = f"{specialty_score:.2f}" if isinstance(specialty_score, (int, float)) else str(specialty_score)

        table.add_row(
            f"[bold yellow]#{i}[/bold yellow]",
            f"[cyan]{path_str}[/cyan]",
            f"[green]{path_distance:.1f}[/green]",
            f"[blue]{path_time:.0f}[/blue]",
            f"[bold magenta]{weighted_score:.3f}[/bold magenta]",
            bed_str,
            specialty_str,
        )

    return table


def create_hospital_table(hospitals: list) -> Table:
    """Create a Rich table for displaying hospitals.

    Args:
        hospitals: List of hospital dictionaries.

    Returns:
        Rich Table object.
    """
    table = Table(
        title="[bold cyan]医联体医院列表[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
        border_style="cyan",
        show_lines=True,
    )

    table.add_column("医院ID", style="cyan", width=15)
    table.add_column("医院名称", style="bold white", min_width=20)
    table.add_column("级别", style="yellow", width=10, justify="center")
    table.add_column("科室数", style="green", width=8, justify="right")
    table.add_column("位置", style="white", width=15)

    level_map = {
        "三级甲等": "三甲",
        "三级乙等": "三乙",
        "二级甲等": "二甲",
        "二级乙等": "二乙",
        "社区": "社区",
    }

    for h in hospitals:
        hospital_id = h.get("id", "N/A")
        name = h.get("name", "N/A")
        level_raw = h.get("level", "")
        level = level_map.get(level_raw, level_raw)
        dept_count = len(h.get("department_ids", []))
        lat = h.get("latitude", "N/A")
        lng = h.get("longitude", "N/A")
        location = f"{lat}, {lng}" if lat and lng else "N/A"

        table.add_row(hospital_id, name, level, str(dept_count), location)

    return table


def create_department_table(departments: list, hospital_name: str | None = None) -> Table:
    """Create a Rich table for displaying departments.

    Args:
        departments: List of department dictionaries.
        hospital_name: Optional hospital name for title.

    Returns:
        Rich Table object.
    """
    title = f"[bold cyan]{hospital_name} 科室列表[/bold cyan]" if hospital_name else "[bold cyan]科室列表[/bold cyan]"

    table = Table(
        title=title,
        show_header=True,
        header_style="bold magenta",
        border_style="cyan",
        show_lines=True,
    )

    table.add_column("科室ID", style="cyan", width=15)
    table.add_column("科室名称", style="bold white", min_width=15)
    table.add_column("所属医院", style="yellow", min_width=15)
    table.add_column("专科方向", style="green", min_width=20)

    for d in departments:
        dept_id = d.get("id", "N/A")
        name = d.get("name", "N/A")
        hospital_id = d.get("hospital_id", "N/A")
        specialties = ", ".join(d.get("specialties", [])) or "无"

        # Truncate long specialty lists
        if len(specialties) > 25:
            specialties = specialties[:22] + "..."

        table.add_row(dept_id, name, hospital_id, specialties)

    return table


def create_hospital_info_panel(hospital: dict) -> Panel:
    """Create a Rich Panel for hospital information.

    Args:
        hospital: Hospital dictionary.

    Returns:
        Rich Panel object.
    """
    hospital_id = hospital.get("id", "N/A")
    name = hospital.get("name", "N/A")
    level = hospital.get("level", "N/A")
    lat = hospital.get("latitude", "N/A")
    lng = hospital.get("longitude", "N/A")
    insurance = hospital.get("medical_insurance_area", "N/A")
    dept_count = len(hospital.get("department_ids", []))

    content = f"""
[bold yellow]ID:[/bold yellow] {hospital_id}
[bold yellow]名称:[/bold yellow] {name}
[bold yellow]级别:[/bold yellow] {level}
[bold yellow]位置:[/bold yellow] {lat}, {lng}
[bold yellow]医保区域:[/bold yellow] {insurance}
[bold yellow]科室数:[/bold yellow] {dept_count}
"""

    return Panel(
        content.strip(),
        title=f"[bold cyan]医院详情: {name}[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    )


def create_explanation_panel(explanation: str, path_num: int) -> Panel:
    """Create a Rich Panel for path explanation.

    Args:
        explanation: Explanation text.
        path_num: Path number for title.

    Returns:
        Rich Panel object.
    """
    # Try to render as markdown if it looks like markdown
    if explanation.startswith("#") or "**" in explanation:
        md = Markdown(explanation)
    else:
        md = explanation

    return Panel(
        md,
        title=f"[bold magenta]推荐理由 ##{path_num}[/bold magenta]",
        border_style="green",
        padding=(1, 2),
    )


def create_path_tree(paths: list, explanations: list[str]) -> Tree:
    """Create a Rich Tree for path visualization.

    Args:
        paths: List of path result dictionaries.
        explanations: List of explanation strings.

    Returns:
        Rich Tree object.
    """
    tree = Tree(
        "[bold cyan]转诊路径推荐[/bold cyan]",
        guide_style="cyan",
    )

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_distance = path_result.get("total_distance", 0)
        weighted_score = path_result.get("weighted_score", 0)
        explanation = explanations[i - 1] if i - 1 < len(explanations) else ""

        # Create branch for this path
        branch = tree.add(
            f"[bold yellow]路径 #{i}[/bold yellow] "
            f"[magenta]得分: {weighted_score:.3f}[/magenta] "
            f"[green]距离: {path_distance:.1f}km[/green]"
        )

        # Add nodes
        for j, node in enumerate(path_nodes):
            if j == 0:
                branch.add(f"[cyan]【起点】[/cyan] {node}")
            elif j == len(path_nodes) - 1:
                branch.add(f"[cyan]【终点】[/cyan] {node}")
            else:
                branch.add(f"[white]    → {node}[/white]")

        # Add explanation preview
        if explanation:
            exp_preview = explanation.strip().split("\n")[0]
            if len(exp_preview) > 60:
                exp_preview = exp_preview[:57] + "..."
            branch.add(f"[dim]💡 {exp_preview}[/dim]")

    return tree


def display_search_progress() -> Progress:
    """Create and return a Progress bar for search operations.

    Returns:
        Rich Progress object.
    """
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=30),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    )


def interactive_select_path(paths: list, explanations: list[str]) -> int | None:
    """Prompt user to select a path and return the selected index.

    Args:
        paths: List of path result dictionaries.
        explanations: List of explanation strings.

    Returns:
        Selected path index (1-based) or None if cancelled.
    """
    if not paths:
        console.print("[yellow]没有可选路径。[/yellow]")
        return None

    console.print("\n[bold cyan]请选择要查看详情的路径编号 (输入数字，0 或 q 退出):[/bold cyan]\n")

    for i, path_result in enumerate(paths, 1):
        path_nodes = path_result.get("path", [])
        path_str = " → ".join(path_nodes) if path_nodes else "N/A"
        if len(path_str) > 50:
            path_str = path_str[:47] + "..."

        weighted_score = path_result.get("weighted_score", 0)
        console.print(f"  [yellow]{i}[/yellow]. {path_str}")
        console.print(f"      [magenta]得分: {weighted_score:.3f}[/magenta]\n")

    while True:
        choice = Prompt.ask(
            "[bold cyan]您的选择[/bold cyan]",
            default="0",
        )

        if choice.lower() in ("q", "0", "c", "取消"):
            return None

        try:
            idx = int(choice)
            if 1 <= idx <= len(paths):
                return idx
            console.print(f"[red]请输入 1-{len(paths)} 之间的数字[/red]")
        except ValueError:
            console.print("[red]请输入有效的数字[/red]")


def print_markdown(content: str) -> None:
    """Print content as rendered Markdown.

    Args:
        content: Markdown formatted string.
    """
    md = Markdown(content)
    console.print(md)


def print_success(message: str) -> None:
    """Print a success message.

    Args:
        message: Success message to print.
    """
    console.print(f"[bold green]✓[/bold green] {message}")


def print_error(message: str) -> None:
    """Print an error message.

    Args:
        message: Error message to print.
    """
    console.print(f"[bold red]✗[/bold red] {message}")


def print_warning(message: str) -> None:
    """Print a warning message.

    Args:
        message: Warning message to print.
    """
    console.print(f"[bold yellow]⚠[/bold yellow] {message}")


def print_info(message: str) -> None:
    """Print an info message.

    Args:
        message: Info message to print.
    """
    console.print(f"[bold blue]ℹ[/bold blue] {message}")
