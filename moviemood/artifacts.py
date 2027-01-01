"""Saving and loading of MovieMood recommendation artifacts.

This module only handles persistence. It never fits a vectorizer or computes
cosine similarity; those steps live in the build pipeline.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from .paths import ARTIFACTS_DIR

ARTIFACT_FILES = {
    "vectorizer": "tfidf_vectorizer.joblib",
    "similarity": "similarity_matrix.joblib",
    "movies": "movies.joblib",
    "metadata": "metadata.json",
}

REQUIRED_MOVIE_COLUMNS = ("id", "title", "release_year")
REQUIRED_METADATA_KEYS = ("artifact_version", "row_count", "tfidf_vocabulary_size")


class ArtifactError(RuntimeError):
    """Base class for artifact persistence errors."""


class ArtifactNotFoundError(ArtifactError):
    """Raised when one or more artifact files are missing."""


class ArtifactIntegrityError(ArtifactError):
    """Raised when loaded artifacts are inconsistent with each other."""


@dataclass(frozen=True)
class RecommendationArtifacts:
    vectorizer: TfidfVectorizer
    similarity: np.ndarray
    movies: pd.DataFrame
    metadata: dict[str, Any]


def artifact_paths(directory: Path | str | None = None) -> dict[str, Path]:
    base = Path(directory) if directory is not None else ARTIFACTS_DIR
    return {key: base / filename for key, filename in ARTIFACT_FILES.items()}


def save_artifacts(
    artifacts: RecommendationArtifacts,
    directory: Path | str | None = None,
) -> Path:
    """Write all recommendation artifacts to *directory*.

    The similarity matrix is stored as float32 (enough precision for ranking)
    and uncompressed for fast startup loading. The smaller artifacts use light
    compression.
    """
    paths = artifact_paths(directory)
    target_dir = paths["metadata"].parent
    target_dir.mkdir(parents=True, exist_ok=True)

    metadata = dict(artifacts.metadata)
    metadata.setdefault("artifact_version", 1)
    metadata["created_at"] = datetime.now(timezone.utc).isoformat()
    metadata["row_count"] = int(len(artifacts.movies))
    metadata["similarity_shape"] = list(artifacts.similarity.shape)
    metadata["similarity_dtype"] = str(artifacts.similarity.dtype)
    metadata["tfidf_vocabulary_size"] = int(len(artifacts.vectorizer.vocabulary_))

    joblib.dump(artifacts.vectorizer, paths["vectorizer"], compress=3)
    joblib.dump(artifacts.similarity, paths["similarity"], compress=0)
    joblib.dump(artifacts.movies, paths["movies"], compress=3)
    with paths["metadata"].open("w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)
        fh.write("\n")

    return target_dir


def load_artifacts(directory: Path | str | None = None) -> RecommendationArtifacts:
    """Load saved artifacts without recomputing TF-IDF or cosine similarity.

    Artifacts use joblib/pickle internally and must only be loaded from the
    project's own generated artifact directory.
    """
    paths = artifact_paths(directory)
    target_dir = paths["metadata"].parent

    missing = [path.name for path in paths.values() if not path.is_file()]
    if missing:
        raise ArtifactNotFoundError(
            f"Missing artifact file(s) in '{target_dir}': {', '.join(missing)}. "
            "Run 'python -m moviemood.build_artifacts' to generate them."
        )

    vectorizer = joblib.load(paths["vectorizer"])
    similarity = joblib.load(paths["similarity"])
    movies = joblib.load(paths["movies"])
    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))

    _validate(vectorizer, similarity, movies, metadata)

    return RecommendationArtifacts(
        vectorizer=vectorizer,
        similarity=similarity,
        movies=movies,
        metadata=metadata,
    )


def _validate(
    vectorizer: Any,
    similarity: Any,
    movies: Any,
    metadata: Any,
) -> None:
    if not isinstance(vectorizer, TfidfVectorizer) or not hasattr(vectorizer, "vocabulary_"):
        raise ArtifactIntegrityError(
            "tfidf_vectorizer.joblib is not a fitted TfidfVectorizer."
        )
    if not isinstance(movies, pd.DataFrame):
        raise ArtifactIntegrityError("movies.joblib is not a pandas DataFrame.")
    if not isinstance(similarity, np.ndarray) or similarity.ndim != 2:
        raise ArtifactIntegrityError("similarity_matrix.joblib is not a 2D array.")
    if not isinstance(metadata, dict):
        raise ArtifactIntegrityError("metadata.json must contain a JSON object.")

    missing_columns = [c for c in REQUIRED_MOVIE_COLUMNS if c not in movies.columns]
    if missing_columns:
        raise ArtifactIntegrityError(
            f"Processed movies DataFrame is missing columns: {missing_columns}"
        )

    missing_keys = [k for k in REQUIRED_METADATA_KEYS if k not in metadata]
    if missing_keys:
        raise ArtifactIntegrityError(f"metadata.json is missing keys: {missing_keys}")

    row_count = len(movies)
    if similarity.shape != (row_count, row_count):
        raise ArtifactIntegrityError(
            f"Similarity shape {similarity.shape} does not match {row_count} movies."
        )
    if int(metadata["row_count"]) != row_count:
        raise ArtifactIntegrityError(
            "metadata.json row_count does not match the processed movies DataFrame."
        )
    if int(metadata["tfidf_vocabulary_size"]) != len(vectorizer.vocabulary_):
        raise ArtifactIntegrityError(
            "metadata.json vocabulary size does not match the fitted vectorizer."
        )
    if "similarity_shape" in metadata and list(metadata["similarity_shape"]) != list(
        similarity.shape
    ):
        raise ArtifactIntegrityError(
            "metadata.json similarity_shape does not match the similarity matrix."
        )
