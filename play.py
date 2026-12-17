"""Local source launcher for the synthetic, standard-library-only Arena."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from rollpilot.arena_live import serve
    raise SystemExit(serve())
