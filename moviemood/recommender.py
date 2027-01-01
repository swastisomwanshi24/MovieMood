"""Content-based movie recommendations backed by saved artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from .artifacts import ArtifactError, RecommendationArtifacts, load_artifacts
from .paths import ARTIFACTS_DIR


def normalize_title(title: Any) -> str:
    """Trim, collapse whitespace and ignore case for title matching."""
    if not isinstance(title, str):
        return ""
    return " ".join(title.strip().split()).casefold()


def _format_genres(value: Any) -> list[str]:
    """Convert stored genre tokens into readable genre names."""
    if not isinstance(value, str):
        return []
    return [token.replace("_", " ") for token in value.split()]


class InvalidMovieTitleError(ValueError):
    """Raised when the supplied movie title is missing or malformed."""


class MovieNotFoundError(ValueError):
    """Raised when a title (or its year/id) is not in the dataset."""


class AmbiguousMovieTitleError(ValueError):
    """Raised when duplicate title candidates need year or movie id."""


class MovieRecommender:
    """Movie recommender that operates entirely on precomputed artifacts."""

    def __init__(self, artifacts: RecommendationArtifacts) -> None:
        self.vectorizer = artifacts.vectorizer
        self.similarity = artifacts.similarity
        self.movies = artifacts.movies
        self.metadata = artifacts.metadata

        self._title_lookup: dict[str, list[int]] = {}
        for position, title in enumerate(self.movies["title"]):
            key = normalize_title(title)
            if key:
                self._title_lookup.setdefault(key, []).append(position)

    @classmethod
    def from_artifacts(cls, directory: Path | str | None = None) -> "MovieRecommender":
        return cls(load_artifacts(directory))

    def format_movie(self, row: pd.Series) -> str:
        year = int(row["release_year"]) if pd.notna(row["release_year"]) else "N/A"
        return f"{row['title']} ({year}) [id={row['id']}]"

    def resolve_movie(
        self,
        movie: str,
        year: int | None = None,
        movie_id: int | None = None,
    ) -> int:
        """Resolve a title to a single row position using metadata only."""
        if not isinstance(movie, str) or not movie.strip():
            raise InvalidMovieTitleError(
                "Invalid movie title: provide a non-empty title string."
            )

        candidates = list(self._title_lookup.get(normalize_title(movie), []))
        if not candidates:
            raise MovieNotFoundError(f"Movie '{movie}' was not found in the dataset.")

        if movie_id is not None:
            candidates = [
                position
                for position in candidates
                if self.movies.iloc[position]["id"] == movie_id
            ]
            if not candidates:
                raise MovieNotFoundError(
                    f"No movie titled '{movie}' with id={movie_id}."
                )
        elif year is not None:
            candidates = [
                position
                for position in candidates
                if pd.notna(self.movies.iloc[position]["release_year"])
                and int(self.movies.iloc[position]["release_year"]) == int(year)
            ]
            if not candidates:
                raise MovieNotFoundError(
                    f"No movie titled '{movie}' was released in {year}."
                )

        if len(candidates) > 1:
            options = "; ".join(
                self.format_movie(self.movies.iloc[position])
                for position in candidates
            )
            raise AmbiguousMovieTitleError(
                f"Multiple movies are titled '{movie}'. "
                f"Pass year= or movie_id= to disambiguate: {options}"
            )

        return candidates[0]

    def recommend(
        self,
        movie: str,
        year: int | None = None,
        movie_id: int | None = None,
        n: int = 5,
        print_results: bool = True,
    ) -> list[dict[str, Any]]:
        """Recommend the *n* most similar movies using the saved similarity matrix."""
        movie_position = self.resolve_movie(movie, year=year, movie_id=movie_id)
        distances = self.similarity[movie_position]

        ranked = sorted(
            (
                (position, float(score))
                for position, score in enumerate(distances)
                if position != movie_position
            ),
            reverse=True,
            key=lambda item: item[1],
        )[:n]

        results = []
        for position, score in ranked:
            row = self.movies.iloc[position]
            if print_results:
                print(f"{self.format_movie(row)}  score={score:.3f}")
            overview = row["overview"] if isinstance(row["overview"], str) else ""
            results.append({
                "id": int(row["id"]),
                "title": row["title"],
                "release_year": (
                    int(row["release_year"])
                    if pd.notna(row["release_year"])
                    else None
                ),
                "genres": _format_genres(row["genres"]),
                "overview": overview,
                "score": score,
            })
        return results


def load_recommender(directory: Path | str | None = None) -> MovieRecommender:
    """Load artifacts once and return a ready-to-use recommender."""
    return MovieRecommender.from_artifacts(directory)


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Recommend movies using saved MovieMood artifacts."
    )
    parser.add_argument("movie", help="Movie title to get recommendations for")
    parser.add_argument("--year", type=int, default=None, help="Release year to disambiguate")
    parser.add_argument("--movie-id", type=int, default=None, help="TMDB id to disambiguate")
    parser.add_argument("--n", type=int, default=5, help="Number of recommendations")
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=ARTIFACTS_DIR,
        help="Directory containing saved artifacts",
    )
    args = parser.parse_args(argv)

    try:
        recommender = load_recommender(args.artifacts_dir)
        recommender.recommend(
            args.movie,
            year=args.year,
            movie_id=args.movie_id,
            n=args.n,
        )
    except (ArtifactError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
