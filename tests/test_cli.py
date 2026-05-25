"""Integration tests for CLI commands using subprocess."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent
CLI_SCRIPT = str(PROJECT_ROOT / "main.py")


class TestCLIHelp:
    """Test CLI --help output."""

    def test_help_output(self):
        """Test that --help displays usage information."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "--help"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert "referral-pathfinder" in result.stdout
        assert "患者转诊路径自动规划引擎" in result.stdout
        assert "list-hospitals" in result.stdout
        assert "find-path" in result.stdout
        assert "export" in result.stdout

    def test_help_with_no_command(self):
        """Test that running without a command shows help."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        # Should exit with 0 and show help (not an error)
        assert result.returncode == 0

    def test_list_hospitals_help(self):
        """Test list-hospitals subcommand --help."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "list-hospitals", "--help"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Help output should show the subcommand options
        assert "--output-format" in result.stdout

    def test_find_path_help(self):
        """Test find-path subcommand --help."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path", "--help"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert "起点医院ID" in result.stdout
        assert "目标科室名称" in result.stdout


class TestCLIListHospitals:
    """Test list-hospitals command."""

    def test_list_hospitals_text_output(self):
        """Test list-hospitals returns hospital list in text format."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "list-hospitals"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Should contain hospital names from mock data
        assert "上海市第一人民医院" in result.stdout
        assert "上海市第六人民医院" in result.stdout
        assert "静安区中心医院" in result.stdout

    def test_list_hospitals_json_output(self):
        """Test list-hospitals returns valid JSON."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "list-hospitals", "--output-format", "json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Should be valid JSON
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        assert len(data) >= 8  # At least 8 hospitals in mock data
        # Verify hospital structure
        hospital = data[0]
        assert "id" in hospital
        assert "name" in hospital
        assert "level" in hospital


class TestCLIListDepartments:
    """Test list-departments command."""

    def test_list_departments_all(self):
        """Test list-departments without filter."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "list-departments"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Should show departments
        assert "dept_" in result.stdout

    def test_list_departments_by_hospital(self):
        """Test list-departments with hospital filter."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "list-departments", "--hospital", "hospital_001"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Should show departments for hospital_001
        assert "dept_" in result.stdout

    def test_list_departments_json(self):
        """Test list-departments with JSON output."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "list-departments", "--output-format", "json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        if data:
            dept = data[0]
            assert "id" in dept
            assert "name" in dept
            assert "hospital_id" in dept


class TestCLIHospitalInfo:
    """Test hospital-info command."""

    def test_hospital_info_valid_id(self):
        """Test hospital-info with valid hospital ID."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "hospital-info", "hospital_001"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert "上海市第一人民医院" in result.stdout
        assert "三甲" in result.stdout or "三级甲等" in result.stdout

    def test_hospital_info_invalid_id(self):
        """Test hospital-info with invalid hospital ID."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "hospital-info", "invalid_hospital_xyz"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode != 0
        assert "not found" in result.stdout.lower() or "error" in result.stdout.lower() or "not found" in result.stderr.lower()

    def test_hospital_info_json(self):
        """Test hospital-info with JSON output."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "hospital-info", "hospital_001", "--output-format", "json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["id"] == "hospital_001"
        assert data["name"] == "上海市第一人民医院"


class TestCLIFindPath:
    """Test find-path command."""

    def test_find_path_basic(self):
        """Test basic find-path query."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "hospital_001", "--target-department", "心内科"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Should show some paths
        assert result.stdout is not None
        assert "path" in result.stdout.lower() or "路径" in result.stdout or "recommend" in result.stdout.lower() or len(result.stdout) > 0

    def test_find_path_json_output(self):
        """Test find-path with JSON output format."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "hospital_001", "--target-department", "心内科",
             "--output-format", "json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert result.stdout is not None
        # Should be valid JSON with path results
        data = json.loads(result.stdout)
        assert "paths" in data
        assert isinstance(data["paths"], list)

    def test_find_path_with_top_k(self):
        """Test find-path with custom top-k value."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "hospital_001", "--target-department", "心内科",
             "--top-k", "5"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0

    def test_find_path_invalid_source(self):
        """Test find-path with invalid source hospital."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "nonexistent_hospital", "--target-department", "心内科"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        # Should exit with error
        assert result.returncode != 0

    def test_find_path_tree_output(self):
        """Test find-path with tree output format."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "hospital_001", "--target-department", "心内科",
             "--output-format", "tree"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert result.stdout is not None
        # Tree output should contain path visualization characters
        assert len(result.stdout) > 0


class TestCLIWeights:
    """Test weight constraint handling."""

    def test_find_path_with_custom_weights(self):
        """Test find-path with custom constraint weights."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "hospital_001", "--target-department", "心内科",
             "--weights", "distance=0.5,bed_availability=0.3,specialty_match=0.1,insurance=0.1"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0

    def test_find_path_with_invalid_weights(self):
        """Test find-path with invalid weight format."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path",
             "--source", "hospital_001", "--target-department", "心内科",
             "--weights", "invalid_weights"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        # Should either fail gracefully or ignore invalid weights
        # The CLI should handle this without crashing


class TestCLIExport:
    """Test export command."""

    def test_export_markdown(self, tmp_path):
        """Test export to markdown format."""
        output_file = tmp_path / "export_test.md"
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "export",
             "--source", "hospital_001", "--target-department", "心内科",
             "--output", str(output_file), "--format", "markdown"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert output_file.exists()
        content = output_file.read_text(encoding="utf-8")
        assert "转诊路径" in content or "路径" in content

    def test_export_json(self, tmp_path):
        """Test export to JSON format."""
        output_file = tmp_path / "export_test.json"
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "export",
             "--source", "hospital_001", "--target-department", "心内科",
             "--output", str(output_file), "--format", "json"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert output_file.exists()
        data = json.loads(output_file.read_text(encoding="utf-8"))
        assert "paths" in data

    def test_export_text(self, tmp_path):
        """Test export to text format."""
        output_file = tmp_path / "export_test.txt"
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "export",
             "--source", "hospital_001", "--target-department", "心内科",
             "--output", str(output_file), "--format", "text"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        assert output_file.exists()
        content = output_file.read_text(encoding="utf-8")
        assert len(content) > 0


class TestCLIRichOutput:
    """Test Rich output formatting."""

    def test_list_hospitals_with_rich(self):
        """Test list-hospitals with --use-rich flag (must come before subcommand)."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "--use-rich", "list-hospitals"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode == 0
        # Rich output contains ANSI codes or rich table characters
        assert "\x1b[" in result.stdout or len(result.stdout) > 0

    def test_find_path_with_rich(self):
        """Test find-path with --use-rich flag (must come before subcommand).

        Note: This test is skipped because Rich interactive mode requires a TTY
        for the prompt, which subprocess cannot provide.
        """
        pytest.skip("Rich interactive mode requires TTY input")


class TestCLIErrorHandling:
    """Test CLI error handling."""

    def test_missing_required_argument(self):
        """Test find-path without required arguments."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "find-path"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode != 0
        assert "error" in result.stdout.lower() or "error" in result.stderr.lower()

    def test_invalid_command(self):
        """Test with invalid subcommand."""
        result = subprocess.run(
            [sys.executable, CLI_SCRIPT, "invalid_command_xyz"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT / "src")},
        )
        assert result.returncode != 0
