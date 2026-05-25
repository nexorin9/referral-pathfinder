"""Pytest configuration for adding src directory to Python path."""

import sys
from pathlib import Path

# Add the project root to Python path so 'src' is importable
project_root = Path(__file__).parent
src_path = str(project_root / "src")

# Insert at the beginning to ensure our src takes priority
if src_path not in sys.path:
    sys.path.insert(0, src_path)
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))