"""Interactive CLI query mode for referral-pathfinder."""



from ..engine.recommender import ReferralPathRecommender
from .rich_output import (
    console,
    create_explanation_panel,
    create_path_table,
    interactive_select_path,
    print_error,
    print_warning,
)


class InteractiveQuerySession:
    """Interactive query session for referral path finding.

    Allows users to input source hospital, target department, and optional
    custom weights, then view and explore results. Supports iterative refinement.
    """

    # Quit commands
    QUIT_COMMANDS = ("quit", "exit", "q", "退出")
    # Help commands
    HELP_COMMANDS = ("help", "h", "帮助")

    def __init__(self, recommender: ReferralPathRecommender):
        """Initialize interactive session.

        Args:
            recommender: ReferralPathRecommender instance.
        """
        self.recommender = recommender
        self.last_paths: list[dict] = []
        self.last_explanations: list[str] = []
        self.last_result: dict | None = None

    def _print_welcome(self) -> None:
        """Print welcome message and instructions."""
        console.print("\n[bold cyan]═══ 转诊路径查询交互模式 ═══[/bold cyan]")
        console.print("[dim]输入 quit / exit / q 可退出[/dim]\n")
        console.print("[bold yellow]提示:[/bold yellow] 输入 [cyan]help[/cyan] 查看可用命令\n")

    def _print_help(self) -> None:
        """Print help message."""
        help_text = """
[bold cyan]可用命令:[/bold cyan]

  [yellow]help[/yellow] / [yellow]h[/yellow]          - 显示此帮助信息
  [yellow]list[/yellow]              - 列出所有医院
  [yellow]info <医院ID>[/yellow]       - 显示医院详情
  [yellow]hospitals[/yellow]          - 列出所有医院 (同 list)
  [yellow]find <起点ID> <目标科室>[/yellow] - 查找转诊路径
  [yellow]weights[/yellow]            - 设置自定义权重
  [yellow]top <数量>[/yellow]           - 设置返回路径数量 (默认3)
  [yellow]last[/yellow]               - 查看上次查询结果
  [yellow]reset[/yellow]              - 重置设置 (权重、top-k)
  [yellow]quit[/yellow] / [yellow]exit[/yellow]    - 退出交互模式

[bold cyan]查询示例:[/bold cyan]
  [dim]find hospital_001 心内科[/dim]
  [dim]find hospital_002 神经内科[/dim]
  [dim]weights distance=0.5,bed_availability=0.3,specialty_match=0.2,insurance=0.0[/dim]
  [dim]top 5[/dim]

[bold cyan]查询结果说明:[/bold cyan]
  查找完成后，您可以输入路径编号查看详细推荐理由。
"""
        console.print(help_text)

    def _parse_weights(self, weights_str: str) -> dict[str, float] | None:
        """Parse weights string.

        Args:
            weights_str: Weight string like 'distance=0.5,bed_availability=0.3,...'.

        Returns:
            Parsed weights dict or None if invalid.
        """
        try:
            weights = {}
            for pair in weights_str.split(","):
                key, value = pair.split("=")
                weights[key.strip()] = float(value.strip())
            return weights
        except (ValueError, TypeError) as e:
            print_error(f"权重格式错误: {e}")
            return None

    def _do_list_hospitals(self) -> None:
        """List all hospitals."""
        hospitals = self.recommender.list_hospitals()
        if not hospitals:
            print_warning("未找到医院数据")
            return

        from cli.rich_output import create_hospital_table
        table = create_hospital_table(hospitals)
        console.print(table)
        console.print(f"\n[dim]共 {len(hospitals)} 家医院[/dim]")

    def _do_hospital_info(self, hospital_id: str) -> None:
        """Show hospital info."""
        hospital = self.recommender.hospital_info(hospital_id)
        if not hospital:
            print_error(f"未找到医院: {hospital_id}")
            return

        from cli.rich_output import create_hospital_info_panel
        panel = create_hospital_info_panel(hospital)
        console.print(panel)

    def _do_find_path(
        self,
        source: str,
        target_department: str,
        top_k: int = 3,
        weights: dict[str, float] | None = None,
    ) -> None:
        """Execute path finding and display results.

        Args:
            source: Source hospital ID.
            target_department: Target department name.
            top_k: Number of paths to return.
            weights: Optional constraint weights.
        """
        try:
            result = self.recommender.find_optimal_referral_path(
                source_hospital_id=source,
                target_department=target_department,
                constraints=weights,
                top_k=top_k,
            )
        except ValueError as e:
            print_error(str(e))
            return

        paths = result.get("paths", [])
        explanations = result.get("explanations", [])

        # Store for later reference
        self.last_paths = paths
        self.last_explanations = explanations
        self.last_result = result

        if not paths:
            print_warning("未找到符合条件的转诊路径")
            return

        # Display results
        console.print()
        table = create_path_table(paths, explanations)
        console.print(table)

        # Allow interactive selection
        console.print()
        selected = interactive_select_path(paths, explanations)
        if selected is not None:
            console.print()
            explanation = explanations[selected - 1] if selected - 1 < len(explanations) else ""
            if explanation:
                panel = create_explanation_panel(explanation, selected)
                console.print(panel)

    def _extract_hospital_id(self, user_input: str) -> str | None:
        """Try to extract hospital ID from partial input.

        Args:
            user_input: User input string.

        Returns:
            Hospital ID if found, None otherwise.
        """
        hospitals = self.recommender.list_hospitals()

        # Direct ID match
        for h in hospitals:
            if h.get("id") == user_input:
                return user_input

        # Partial name match
        matched = []
        for h in hospitals:
            name = h.get("name", "").lower()
            if user_input.lower() in name:
                matched.append(h)

        if len(matched) == 1:
            return matched[0].get("id")
        elif len(matched) > 1:
            console.print(f"[yellow]多个医院匹配 '{user_input}':[/yellow]")
            for h in matched:
                console.print(f"  - {h.get('name')} ({h.get('id')})")
            console.print("[dim]请使用完整ID[/dim]")
            return None

        return None

    def run(self) -> None:
        """Run the interactive session loop."""
        self._print_welcome()

        # Session state
        current_weights: dict[str, float] | None = None
        current_top_k: int = 3

        # Command history for easy repeat
        last_find_args: tuple[str, str] | None = None

        while True:
            try:
                user_input = console.input("\n[bold green]>>>[/bold green] ").strip()
            except (KeyboardInterrupt, EOFError):
                console.print("\n[dim]退出交互模式[/dim]")
                break

            # Skip empty input
            if not user_input:
                continue

            # Check for quit
            if user_input.lower() in self.QUIT_COMMANDS:
                console.print("[dim]退出交互模式，再见！[/dim]")
                break

            # Check for help
            if user_input.lower() in self.HELP_COMMANDS:
                self._print_help()
                continue

            # Parse command
            parts = user_input.split(maxsplit=2)
            cmd = parts[0].lower()
            args = parts[1:] if len(parts) > 1 else []

            # Simple commands
            if cmd == "list" or cmd == "hospitals":
                self._do_list_hospitals()
                continue

            if cmd == "info" and len(args) >= 1:
                self._do_hospital_info(args[0])
                continue

            if cmd == "last":
                if self.last_paths:
                    console.print()
                    table = create_path_table(self.last_paths, self.last_explanations)
                    console.print(table)
                    console.print()
                    selected = interactive_select_path(self.last_paths, self.last_explanations)
                    if selected is not None and selected - 1 < len(self.last_explanations):
                        console.print()
                        panel = create_explanation_panel(
                            self.last_explanations[selected - 1], selected
                        )
                        console.print(panel)
                else:
                    print_warning("没有可显示的上次查询结果")
                continue

            if cmd == "reset":
                current_weights = None
                current_top_k = 3
                console.print("[green]设置已重置[/green]")
                continue

            if cmd == "top" and len(args) >= 1:
                try:
                    current_top_k = int(args[0])
                    if current_top_k < 1:
                        raise ValueError("must be >= 1")
                    console.print(f"[green]返回路径数量设置为: {current_top_k}[/green]")
                except ValueError:
                    print_error("请输入有效的数字 (>= 1)")
                continue

            if cmd == "weights" and len(args) >= 1:
                parsed = self._parse_weights(args[0])
                if parsed:
                    current_weights = parsed
                    console.print("[green]权重设置成功[/green]")
                    self._print_current_weights(current_weights)
                continue

            if cmd == "show":
                if args and args[0].lower() == "weights":
                    self._print_current_weights(current_weights)
                elif args and args[0].lower() == "top":
                    console.print(f"[cyan]当前 top-k: {current_top_k}[/cyan]")
                else:
                    print_warning("用法: show weights | show top")
                continue

            # Find command
            if cmd == "find" and len(args) >= 2:
                source_input = args[0]
                target_dept = args[1]

                # Resolve source to hospital ID
                source_id = self._extract_hospital_id(source_input)
                if not source_id:
                    continue

                self._do_find_path(
                    source_id,
                    target_dept,
                    top_k=current_top_k,
                    weights=current_weights,
                )
                last_find_args = (source_id, target_dept)
                continue

            # If command not recognized, try to interpret as find command
            if len(parts) >= 2:
                # Assume format: find <source> <target>
                self._do_find_path(
                    parts[0],
                    parts[1],
                    top_k=current_top_k,
                    weights=current_weights,
                )
                last_find_args = (parts[0], parts[1])
                continue

            # Unrecognized command
            print_warning(f"未识别的命令: {cmd}")
            console.print("输入 [cyan]help[/cyan] 查看可用命令")

    def _print_current_weights(self, weights: dict[str, float] | None) -> None:
        """Print current weight settings.

        Args:
            weights: Current weights dict or None.
        """
        if not weights:
            console.print("[cyan]当前权重: (默认)[/cyan]")
            return

        console.print("[cyan]当前权重:[/cyan]")
        for key, value in weights.items():
            console.print(f"  - {key}: {value:.1f}")


def run_interactive_session(recommender: ReferralPathRecommender) -> None:
    """Run an interactive query session.

    Args:
        recommender: ReferralPathRecommender instance.
    """
    session = InteractiveQuerySession(recommender)
    session.run()
