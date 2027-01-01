"""CLI entry point for generating MovieMood artifacts.

Usage:
    python -m moviemood.build_artifacts
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .artifacts import artifact_paths
from .paths import ARTIFACTS_DIR
from .pipeline import build_and_save_artifacts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and save MovieMood TF-IDF, similarity and movie artifacts."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ARTIFACTS_DIR,
        help="Directory to write artifacts into (default: <project root>/artifacts)",
    )
    args = parser.parse_args(argv)

    artifacts, saved_to = build_and_save_artifacts(args.output_dir)
    paths = artifact_paths(saved_to)

    print(f"Saved artifacts to: {saved_to}")
    print(f"  movies:           {artifacts.movies.shape[0]} rows -> {paths['movies']}")
    print(f"  tfidf vocabulary: {len(artifacts.vectorizer.vocabulary_)} -> {paths['vectorizer']}")
    print(f"  similarity shape: {artifacts.similarity.shape} -> {paths['similarity']}")
    print(f"  metadata:         -> {paths['metadata']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
