"""CLI main entry point for referral-pathfinder.

Usage:
    python main.py list-hospitals
    python main.py --source hospital_001 --target-department 心内科
    python main.py --interactive
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.cli.main import main

if __name__ == "__main__":
    main()