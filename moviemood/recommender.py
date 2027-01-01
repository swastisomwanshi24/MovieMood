"""Content-based movie recommendations backed by saved artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from .artifacts import ArtifactError, RecommendationArtifacts, load_artifacts
from .paths import ARTIFACTS_DIR
from .people import load_or_build_people_index, normalize_person_name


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


def _format_person_token(token: str) -> str:
    """Turn a stored name token such as 'tom_hanks' into 'Tom Hanks'."""
    words: list[str] = []
    for word in token.replace("_", " ").split():
        lowered = word.casefold()
        if len(lowered) == 1 and lowered.isalpha():
            words.append(f"{lowered.upper()}.")
        elif lowered in {"jr", "sr"}:
            words.append(f"{lowered.capitalize()}.")
        elif lowered in {"ii", "iii", "iv", "vi", "vii", "viii", "ix"}:
            words.append(lowered.upper())
        else:
            words.append(word[:1].upper() + word[1:])
    return " ".join(words)


def _format_people(value: Any) -> list[str]:
    """Convert stored cast/crew name tokens into readable display names."""
    if not isinstance(value, str):
        return []
    people: list[str] = []
    seen: set[str] = set()
    for token in value.split():
        display_name = _format_person_token(token)
        if display_name and display_name not in seen:
            seen.add(display_name)
            people.append(display_name)
    return people


def _poster_path(row: pd.Series) -> str | None:
    """Return the stored TMDB poster path when available."""
    if "poster_path" not in row.index:
        return None
    value = row["poster_path"]
    if not isinstance(value, str):
        return None
    clean = value.strip()
    return clean or None


class InvalidSearchQueryError(ValueError):
    """Raised when a search query or search type is missing or malformed."""


class InvalidMovieTitleError(InvalidSearchQueryError):
    """Raised when the supplied movie title is missing or malformed."""


class MovieNotFoundError(ValueError):
    """Raised when a title (or its year/id) is not in the dataset."""


class PersonNotFoundError(ValueError):
    """Raised when an actor or director is absent from the credits index."""


class SearchNotFoundError(ValueError):
    """Raised when auto-detection finds no movie, actor or director match."""


class AmbiguousMovieTitleError(ValueError):
    """Raised when duplicate title candidates need year or movie id."""


class MovieRecommender:
    """Movie recommender that operates entirely on precomputed artifacts."""

    def __init__(
        self,
        artifacts: RecommendationArtifacts,
        people_index: dict[str, Any] | None = None,
    ) -> None:
        self.vectorizer = artifacts.vectorizer
        self.similarity = artifacts.similarity
        self.movies = artifacts.movies
        self.metadata = artifacts.metadata
        self.people_index = (
            people_index
            if people_index is not None
            else load_or_build_people_index()
        )

        self._title_lookup: dict[str, list[int]] = {}
        for position, title in enumerate(self.movies["title"]):
            key = normalize_title(title)
            if key:
                self._title_lookup.setdefault(key, []).append(position)
        self._movie_id_to_position = {
            int(movie_id): position
            for position, movie_id in enumerate(self.movies["id"])
        }

    @classmethod
    def from_artifacts(cls, directory: Path | str | None = None) -> "MovieRecommender":
        artifacts = load_artifacts(directory)
        people_index = load_or_build_people_index(directory)
        return cls(artifacts, people_index=people_index)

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

    def _movie_info(self, row: pd.Series) -> dict[str, Any]:
        return {
            "id": int(row["id"]),
            "title": row["title"],
            "release_year": (
                int(row["release_year"])
                if pd.notna(row["release_year"])
                else None
            ),
        }

    def _recommendation_payload(
        self,
        row: pd.Series,
        score: float,
        print_results: bool = False,
    ) -> dict[str, Any]:
        if print_results:
            print(f"{self.format_movie(row)}  score={score:.3f}")
        overview = row["overview"] if isinstance(row["overview"], str) else ""
        return {
            "id": int(row["id"]),
            "title": row["title"],
            "release_year": (
                int(row["release_year"])
                if pd.notna(row["release_year"])
                else None
            ),
            "genres": _format_genres(row["genres"]),
            "cast": _format_people(row.get("cast")),
            "directors": _format_people(row.get("crew")),
            "overview": overview,
            "poster_path": _poster_path(row),
            "score": score,
        }

    def _rank_similarity_scores(
        self,
        scores: Any,
        excluded_positions: set[int],
        n: int,
        print_results: bool = False,
    ) -> list[dict[str, Any]]:
        ranked = sorted(
            (
                (position, float(score))
                for position, score in enumerate(scores)
                if position not in excluded_positions
            ),
            reverse=True,
            key=lambda item: item[1],
        )[:n]
        return [
            self._recommendation_payload(
                self.movies.iloc[position],
                score,
                print_results=print_results,
            )
            for position, score in ranked
        ]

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
        return self._rank_similarity_scores(
            self.similarity[movie_position],
            excluded_positions={movie_position},
            n=n,
            print_results=print_results,
        )

    def _lookup_person(self, name: str, role: str) -> dict[str, Any] | None:
        key = normalize_person_name(name)
        if not key:
            return None
        bucket_key = "actors" if role == "actor" else "directors"
        entry = self.people_index.get(bucket_key, {}).get(key)
        if not isinstance(entry, dict):
            return None

        positions: list[int] = []
        seen: set[int] = set()
        for movie_id_value in entry.get("movie_ids", []):
            try:
                movie_id = int(movie_id_value)
            except (TypeError, ValueError):
                continue
            position = self._movie_id_to_position.get(movie_id)
            if position is not None and position not in seen:
                seen.add(position)
                positions.append(position)
        if not positions:
            return None
        positions.sort()
        display_name = entry.get("name")
        if not isinstance(display_name, str) or not display_name.strip():
            display_name = " ".join(str(name).strip().split())
        return {
            "role": role,
            "name": display_name,
            "movie_count": len(positions),
            "positions": positions,
        }

    @staticmethod
    def _matched_person_payload(match: dict[str, Any]) -> dict[str, Any]:
        return {
            "name": match["name"],
            "role": match["role"],
            "movie_count": match["movie_count"],
        }

    def resolve_actor(self, actor_name: str) -> dict[str, Any]:
        """Resolve an actor name against the full credits cast index."""
        if not isinstance(actor_name, str) or not actor_name.strip():
            raise InvalidSearchQueryError(
                "Invalid actor name: provide a non-empty name string."
            )
        match = self._lookup_person(actor_name, "actor")
        if match is None:
            clean_name = " ".join(actor_name.strip().split())
            raise PersonNotFoundError(
                f"No actor named '{clean_name}' was found in the cast data."
            )
        return match

    def resolve_director(self, director_name: str) -> dict[str, Any]:
        """Resolve a director name against the credits crew index."""
        if not isinstance(director_name, str) or not director_name.strip():
            raise InvalidSearchQueryError(
                "Invalid director name: provide a non-empty name string."
            )
        match = self._lookup_person(director_name, "director")
        if match is None:
            clean_name = " ".join(director_name.strip().split())
            raise PersonNotFoundError(
                f"No director named '{clean_name}' was found in the crew data."
            )
        return match

    def _recommend_for_person_match(
        self,
        match: dict[str, Any],
        n: int = 5,
        print_results: bool = False,
    ) -> list[dict[str, Any]]:
        """Return the matched person's own films, ordered newest first.

        Every film in the person's filmography is eligible, including the seed
        films themselves. The combined similarity profile is still used for
        each film's score so the API payload remains consistent.
        """
        seed_positions = list(match["positions"])
        if not seed_positions:
            return []
        combined_scores = self.similarity[seed_positions].mean(axis=0)

        def sort_key(position: int) -> tuple[int, float, int]:
            row = self.movies.iloc[position]
            release_year = (
                int(row["release_year"])
                if pd.notna(row["release_year"])
                else -1
            )
            return (
                release_year,
                float(combined_scores[position]),
                int(row["id"]),
            )

        ranked_positions = sorted(
            seed_positions,
            key=sort_key,
            reverse=True,
        )[:n]
        return [
            self._recommendation_payload(
                self.movies.iloc[position],
                float(combined_scores[position]),
                print_results=print_results,
            )
            for position in ranked_positions
        ]

    def recommend_for_actor(
        self,
        actor_name: str,
        n: int = 5,
        print_results: bool = True,
    ) -> dict[str, Any]:
        """Return the newest films featuring an actor."""
        match = self.resolve_actor(actor_name)
        return {
            "matched_person": self._matched_person_payload(match),
            "recommendations": self._recommend_for_person_match(
                match,
                n=n,
                print_results=print_results,
            ),
        }

    def recommend_for_director(
        self,
        director_name: str,
        n: int = 5,
        print_results: bool = True,
    ) -> dict[str, Any]:
        """Return the newest films directed by a director."""
        match = self.resolve_director(director_name)
        return {
            "matched_person": self._matched_person_payload(match),
            "recommendations": self._recommend_for_person_match(
                match,
                n=n,
                print_results=print_results,
            ),
        }

    @staticmethod
    def _alternative_payload(
        search_type: str,
        name: str,
        movie_count: int,
    ) -> dict[str, Any]:
        return {
            "search_type": search_type,
            "name": name,
            "movie_count": movie_count,
        }

    def _search_alternatives(
        self,
        current_type: str,
        movie_positions: list[int],
        actor_match: dict[str, Any] | None,
        director_match: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        alternatives: list[dict[str, Any]] = []
        if current_type != "movie" and movie_positions:
            first_row = self.movies.iloc[movie_positions[0]]
            alternatives.append(
                self._alternative_payload(
                    "movie",
                    str(first_row["title"]),
                    len(movie_positions),
                )
            )
        if current_type != "actor" and actor_match:
            alternatives.append(
                self._alternative_payload(
                    "actor",
                    actor_match["name"],
                    actor_match["movie_count"],
                )
            )
        if current_type != "director" and director_match:
            alternatives.append(
                self._alternative_payload(
                    "director",
                    director_match["name"],
                    director_match["movie_count"],
                )
            )
        return alternatives

    def search(
        self,
        query: str,
        year: int | None = None,
        movie_id: int | None = None,
        search_type: str = "auto",
        n: int = 5,
        print_results: bool = False,
    ) -> dict[str, Any]:
        """Search by movie title, actor name, or director name.

        ``search_type="auto"`` prefers an exact movie title match, then an
        actor/director match. Exact matches in other categories are returned as
        ``alternatives`` so callers can let the user switch interpretation.
        """
        if search_type not in {"auto", "movie", "actor", "director"}:
            raise InvalidSearchQueryError(
                f"Invalid search type '{search_type}'. "
                "Use auto, movie, actor, or director."
            )
        if not isinstance(query, str) or not query.strip():
            raise InvalidSearchQueryError(
                "Invalid search query: provide a movie title, actor name, or director name."
            )

        clean_query = query.strip()
        movie_positions = list(
            self._title_lookup.get(normalize_title(clean_query), [])
        )
        actor_match = self._lookup_person(clean_query, "actor")
        director_match = self._lookup_person(clean_query, "director")

        if search_type == "auto":
            if movie_positions:
                resolved_type = "movie"
            elif actor_match and director_match:
                resolved_type = (
                    "actor"
                    if actor_match["movie_count"] >= director_match["movie_count"]
                    else "director"
                )
            elif actor_match:
                resolved_type = "actor"
            elif director_match:
                resolved_type = "director"
            else:
                raise SearchNotFoundError(
                    f"No movie, actor, or director matching '{clean_query}' "
                    "was found in the dataset."
                )
        elif search_type == "movie":
            resolved_type = "movie"
        elif search_type == "actor":
            resolved_type = "actor"
        else:
            resolved_type = "director"

        resolved_movie: dict[str, Any] | None = None
        matched_person: dict[str, Any] | None = None
        recommendations: list[dict[str, Any]]

        if resolved_type == "movie":
            movie_position = self.resolve_movie(
                clean_query,
                year=year,
                movie_id=movie_id,
            )
            resolved_movie = self._movie_info(self.movies.iloc[movie_position])
            recommendations = self._rank_similarity_scores(
                self.similarity[movie_position],
                excluded_positions={movie_position},
                n=n,
                print_results=print_results,
            )
        elif resolved_type == "actor":
            match = actor_match or self.resolve_actor(clean_query)
            matched_person = self._matched_person_payload(match)
            recommendations = self._recommend_for_person_match(
                match,
                n=n,
                print_results=print_results,
            )
        else:
            match = director_match or self.resolve_director(clean_query)
            matched_person = self._matched_person_payload(match)
            recommendations = self._recommend_for_person_match(
                match,
                n=n,
                print_results=print_results,
            )

        return {
            "query": query,
            "search_type": resolved_type,
            "resolved_movie": resolved_movie,
            "matched_person": matched_person,
            "alternatives": self._search_alternatives(
                resolved_type,
                movie_positions,
                actor_match,
                director_match,
            ),
            "recommendations": recommendations,
        }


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
