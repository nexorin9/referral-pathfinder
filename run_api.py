"""FastAPI server entry point for referral-pathfinder.

Usage:
    python run_api.py
    uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
"""

import sys
from pathlib import Path

# Add src to path for imports
src_path = str(Path(__file__).parent / "src")
if src_path not in sys.path:
    sys.path.insert(0, src_path)

import uvicorn
from api.config import API_HOST, API_PORT, API_LOG_LEVEL


def main():
    """Run the FastAPI server."""
    uvicorn.run(
        "api.main:app",
        host=API_HOST,
        port=API_PORT,
        log_level=API_LOG_LEVEL.lower(),
        reload=False,
    )


if __name__ == "__main__":
    main()