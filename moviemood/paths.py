"""Project-relative filesystem paths for MovieMood."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MOVIES_CSV = PROJECT_ROOT / "tmdb_5000_movies.csv"
CREDITS_CSV = PROJECT_ROOT / "tmdb_5000_credits.csv"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
