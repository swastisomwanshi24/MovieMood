"""Build MovieMood's processed data, TF-IDF matrix and cosine similarity.

This mirrors the finalized experimentation pipeline from tests.ipynb and is
only run when artifacts need to be (re)generated.
"""

from __future__ import annotations

import ast
import re
from dataclasses import replace
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .artifacts import RecommendationArtifacts, save_artifacts
from .paths import ARTIFACTS_DIR, CREDITS_CSV, MOVIES_CSV, POSTER_CACHE_FILENAME
from .posters import attach_poster_paths_to_frame, load_poster_paths

FEATURE_WEIGHTS = {
    "genres": 4,
    "keywords": 2,
    "cast": 1,
    "crew": 3,  # crew column stores the director(s)
    "overview": 1,
}

TFIDF_MAX_FEATURES = 5000
TFIDF_STOP_WORDS = "english"
ARTIFACT_VERSION = 1
SIMILARITY_DTYPE = np.float32


def _parse_names(text: str) -> list[str]:
    result = []
    for item in ast.literal_eval(text):
        result.append(item["name"])
    return result


def _safe_parse(value: Any) -> list[Any]:
    if pd.isna(value):
        return []
    try:
        return ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return []


def _get_cast(cast_list: Iterable[Any]) -> list[str]:
    return [
        person["name"]
        for person in list(cast_list)[:3]
        if isinstance(person, dict) and person.get("name")
    ]


def _get_director(crew_list: Iterable[Any]) -> list[str]:
    return [
        person["name"]
        for person in crew_list
        if isinstance(person, dict)
        and person.get("job") == "Director"
        and person.get("name")
    ]


def normalize_phrase(text: Any) -> str:
    """Lowercase and turn a multi-word phrase/name into one stable token."""
    text = str(text).lower()
    text = re.sub(r"['\u2019]s\b", "", text)  # drop possessives like "Andy's"
    return re.sub(r"[^\w]+", "_", text).strip("_")


def phrase_tokens(items: Iterable[Any]) -> list[str]:
    tokens = []
    for item in items:
        token = normalize_phrase(item)
        if len(token) > 2 and token != "the":
            tokens.append(token)
    return tokens


def _overview_tokens(text: Any) -> str:
    return " ".join(
        token
        for token in (normalize_phrase(word) for word in str(text).split())
        if token and token != "_"
    )


def _weighted_text(series: pd.Series, weight: int) -> pd.Series:
    return series.apply(lambda text: " ".join([text] * weight))


def _clean_poster_path(value: Any) -> str | None:
    """Keep a TMDB poster path if present, otherwise store None."""
    if not isinstance(value, str):
        return None
    clean = value.strip()
    if not clean:
        return None
    return clean if clean.startswith("/") else f"/{clean}"


def build_processed_movies(
    movies_csv=MOVIES_CSV,
    credits_csv=CREDITS_CSV,
) -> pd.DataFrame:
    """Return the processed movie DataFrame (the notebook's ``new_df``)."""
    movies = pd.read_csv(movies_csv)
    credits = pd.read_csv(credits_csv)

    movies["genres"] = movies["genres"].apply(_parse_names)
    movies["keywords"] = movies["keywords"].apply(_parse_names)

    credits["cast"] = credits["cast"].apply(_safe_parse)
    credits["crew"] = credits["crew"].apply(_safe_parse)
    credits["cast"] = credits["cast"].apply(_get_cast)
    credits["crew"] = credits["crew"].apply(_get_director)

    new_df = movies[
        ["id", "title", "genres", "keywords", "overview", "release_date"]
    ].copy()
    new_df["release_year"] = pd.to_datetime(
        new_df["release_date"], errors="coerce"
    ).dt.year
    # Poster paths are display metadata only: they never enter the TF-IDF tags.
    if "poster_path" in movies.columns:
        new_df["poster_path"] = movies["poster_path"].apply(_clean_poster_path)
    else:
        new_df["poster_path"] = None
    new_df["overview"] = new_df["overview"].fillna("")

    new_df["genres"] = new_df["genres"].apply(
        lambda x: " ".join(phrase_tokens(x))
    )
    new_df["keywords"] = new_df["keywords"].apply(
        lambda x: " ".join(phrase_tokens(x))
    )

    credits_small = credits[["movie_id", "cast", "crew"]]
    new_df = new_df.merge(
        credits_small,
        left_on="id",
        right_on="movie_id",
        how="left",
    )

    for col in ["cast", "crew"]:
        new_df[col] = new_df[col].apply(
            lambda x: x if isinstance(x, list) else []
        )

    new_df["cast"] = new_df["cast"].apply(
        lambda x: " ".join(phrase_tokens(x))
    )
    new_df["crew"] = new_df["crew"].apply(
        lambda x: " ".join(phrase_tokens(x))
    )
    new_df["overview"] = new_df["overview"].apply(_overview_tokens)

    new_df["tags"] = (
        _weighted_text(new_df["genres"], FEATURE_WEIGHTS["genres"]) + " " +
        _weighted_text(new_df["keywords"], FEATURE_WEIGHTS["keywords"]) + " " +
        _weighted_text(new_df["overview"], FEATURE_WEIGHTS["overview"]) + " " +
        _weighted_text(new_df["cast"], FEATURE_WEIGHTS["cast"]) + " " +
        _weighted_text(new_df["crew"], FEATURE_WEIGHTS["crew"])
    )

    # Drop columns that duplicate information already present as id/release_year.
    new_df = new_df.drop(columns=["movie_id", "release_date"]).reset_index(drop=True)
    return new_df


def build_recommendation_artifacts(
    movies_csv=MOVIES_CSV,
    credits_csv=CREDITS_CSV,
) -> RecommendationArtifacts:
    """Fit TF-IDF + cosine similarity and return all artifacts in memory."""
    movies = build_processed_movies(movies_csv=movies_csv, credits_csv=credits_csv)

    vectorizer = TfidfVectorizer(
        max_features=TFIDF_MAX_FEATURES,
        stop_words=TFIDF_STOP_WORDS,
    )
    tfidf_matrix = vectorizer.fit_transform(movies["tags"])
    similarity = cosine_similarity(tfidf_matrix).astype(SIMILARITY_DTYPE)

    metadata = {
        "artifact_version": ARTIFACT_VERSION,
        "tfidf_max_features": TFIDF_MAX_FEATURES,
        "tfidf_stop_words": TFIDF_STOP_WORDS,
        "feature_weights": dict(FEATURE_WEIGHTS),
        "movie_columns": list(movies.columns),
    }

    return RecommendationArtifacts(
        vectorizer=vectorizer,
        similarity=similarity,
        movies=movies,
        metadata=metadata,
    )


def build_and_save_artifacts(
    directory=ARTIFACTS_DIR,
    movies_csv=MOVIES_CSV,
    credits_csv=CREDITS_CSV,
) -> tuple[RecommendationArtifacts, Path]:
    """Build all artifacts and persist them to *directory*."""
    artifacts = build_recommendation_artifacts(
        movies_csv=movies_csv,
        credits_csv=credits_csv,
    )

    # If poster metadata was fetched earlier, re-apply it after a rebuild so
    # the stored movies keep their poster paths without retraining anything.
    cache_path = Path(directory) / POSTER_CACHE_FILENAME
    if cache_path.is_file():
        poster_paths = load_poster_paths(cache_path)
        if poster_paths:
            artifacts = replace(
                artifacts,
                movies=attach_poster_paths_to_frame(artifacts.movies, poster_paths),
            )

    saved_to = save_artifacts(artifacts, directory)
    return artifacts, saved_to
