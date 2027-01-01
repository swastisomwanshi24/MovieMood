"""Full-cast and director lookup index for MovieMood person searches.

The TF-IDF tags only keep the top three billed cast members, so that data is
not enough to find every movie featuring an actor. This module builds a
compact lookup from the original TMDB credits CSV without changing the
processed tags, vectorizer, or cosine similarity matrix.
"""

from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from .paths import ARTIFACTS_DIR, CREDITS_CSV, PEOPLE_INDEX, PEOPLE_INDEX_FILENAME

INDEX_VERSION = 1
INDEX_ROLES = (("actors", "actor"), ("directors", "director"))


class PeopleIndexError(RuntimeError):
    """Raised when the people index cannot be built, loaded, or validated."""


def normalize_person_name(name: Any) -> str:
    """Trim, collapse whitespace and ignore case for person name matching."""
    if not isinstance(name, str):
        return ""
    return " ".join(name.strip().split()).casefold()


def _clean_display_name(name: Any) -> str:
    if not isinstance(name, str):
        return ""
    return " ".join(name.strip().split())


def _parse_people_list(value: Any) -> list[Any]:
    if not isinstance(value, str) or not value.strip():
        return []
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError, TypeError):
        return []
    return parsed if isinstance(parsed, list) else []


def _build_bucket(
    movies_by_person: dict[str, set[int]],
    names_by_person: dict[str, Counter[str]],
) -> dict[str, dict[str, Any]]:
    bucket: dict[str, dict[str, Any]] = {}
    for key in sorted(movies_by_person):
        variants = names_by_person[key]
        display_name = max(
            variants.items(),
            key=lambda item: (item[1], len(item[0])),
        )[0]
        bucket[key] = {
            "name": display_name,
            "movie_ids": sorted(movies_by_person[key]),
        }
    return bucket


def build_people_index(credits_csv: Path | str = CREDITS_CSV) -> dict[str, Any]:
    """Parse the original credits dataset into an actor + director index."""
    source_path = Path(credits_csv)
    if not source_path.is_file():
        raise PeopleIndexError(f"Credits dataset not found: {source_path}")

    try:
        credits = pd.read_csv(source_path, usecols=["movie_id", "cast", "crew"])
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        raise PeopleIndexError(
            f"Could not read credits dataset '{source_path}': {exc}"
        ) from exc

    actor_movies: dict[str, set[int]] = defaultdict(set)
    director_movies: dict[str, set[int]] = defaultdict(set)
    actor_names: dict[str, Counter[str]] = defaultdict(Counter)
    director_names: dict[str, Counter[str]] = defaultdict(Counter)
    cast_entry_count = 0
    director_entry_count = 0

    for movie_id_value, cast_value, crew_value in credits.itertuples(
        index=False, name=None
    ):
        if pd.isna(movie_id_value):
            continue
        try:
            movie_id = int(movie_id_value)
        except (TypeError, ValueError):
            continue

        for person in _parse_people_list(cast_value):
            if not isinstance(person, dict):
                continue
            display_name = _clean_display_name(person.get("name"))
            key = normalize_person_name(display_name)
            if not key:
                continue
            actor_movies[key].add(movie_id)
            actor_names[key][display_name] += 1
            cast_entry_count += 1

        for person in _parse_people_list(crew_value):
            if not isinstance(person, dict) or person.get("job") != "Director":
                continue
            display_name = _clean_display_name(person.get("name"))
            key = normalize_person_name(display_name)
            if not key:
                continue
            director_movies[key].add(movie_id)
            director_names[key][display_name] += 1
            director_entry_count += 1

    return {
        "artifact_version": INDEX_VERSION,
        "source": source_path.name,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "cast_entry_count": cast_entry_count,
        "director_entry_count": director_entry_count,
        "actors": _build_bucket(actor_movies, actor_names),
        "directors": _build_bucket(director_movies, director_names),
    }


def _validate_people_index(index: Any) -> None:
    if not isinstance(index, dict):
        raise PeopleIndexError("People index must be a dictionary.")

    for bucket_key, _ in INDEX_ROLES:
        bucket = index.get(bucket_key)
        if not isinstance(bucket, dict):
            raise PeopleIndexError(f"People index is missing '{bucket_key}'.")

        for key, entry in bucket.items():
            if not isinstance(key, str) or not key:
                raise PeopleIndexError("People index contains an invalid name key.")
            if not isinstance(entry, dict):
                raise PeopleIndexError(
                    f"People index entry for '{key}' must be a dictionary."
                )
            display_name = entry.get("name")
            if not isinstance(display_name, str) or not display_name.strip():
                raise PeopleIndexError(
                    f"People index entry for '{key}' is missing a display name."
                )
            movie_ids = entry.get("movie_ids")
            if not isinstance(movie_ids, list) or not all(
                isinstance(movie_id, int) for movie_id in movie_ids
            ):
                raise PeopleIndexError(
                    f"People index entry for '{key}' has invalid movie ids."
                )


def people_index_path(directory: Path | str | None = None) -> Path:
    base = Path(directory) if directory is not None else ARTIFACTS_DIR
    return base / PEOPLE_INDEX_FILENAME


def save_people_index(
    index: dict[str, Any],
    path: Path | str = PEOPLE_INDEX,
) -> Path:
    """Persist the people index to the given artifact path."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f"{target.name}.tmp")
    joblib.dump(index, temporary, compress=3)
    temporary.replace(target)
    return target


def load_people_index(path: Path | str = PEOPLE_INDEX) -> dict[str, Any]:
    """Load a previously generated people index from the artifacts directory.

    The index is serialized with joblib/pickle and must only be loaded from the
    project's own generated artifact directory.
    """
    source = Path(path)
    if not source.is_file():
        raise PeopleIndexError(
            f"People index not found at '{source}'. "
            "Run 'python -m moviemood.people' to build it."
        )

    try:
        index = joblib.load(source)
    except Exception as exc:
        raise PeopleIndexError(
            f"Could not load people index from '{source}': {exc}"
        ) from exc

    _validate_people_index(index)
    return index


def load_or_build_people_index(
    directory: Path | str | None = None,
    credits_csv: Path | str = CREDITS_CSV,
) -> dict[str, Any]:
    """Load the saved people index, falling back to building it if absent."""
    path = people_index_path(directory)
    if path.is_file():
        return load_people_index(path)

    index = build_people_index(credits_csv)
    try:
        save_people_index(index, path)
    except OSError:
        pass
    return index


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the MovieMood full-cast and director search index."
    )
    parser.add_argument(
        "--credits-csv",
        type=Path,
        default=CREDITS_CSV,
        help="Path to tmdb_5000_credits.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PEOPLE_INDEX,
        help="Path to write the people index joblib file",
    )
    args = parser.parse_args(argv)

    try:
        index = build_people_index(args.credits_csv)
        saved_to = save_people_index(index, args.output)
    except (PeopleIndexError, OSError) as exc:
        parser.error(str(exc))

    print(f"Saved people index to: {saved_to}")
    print(f"  actors:                 {len(index['actors'])}")
    print(f"  directors:              {len(index['directors'])}")
    print(f"  cast entries indexed:   {index['cast_entry_count']}")
    print(f"  director entries found: {index['director_entry_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
