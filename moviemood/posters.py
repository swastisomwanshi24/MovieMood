"""Fetch TMDB poster paths (metadata only) and attach them to MovieMood artifacts.

This module never downloads images and never touches the TF-IDF vectorizer or
the similarity matrix. It only stores a small ``movie id -> poster_path`` JSON
cache and adds a ``poster_path`` column to the saved movies DataFrame.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import joblib
import pandas as pd

from .artifacts import artifact_paths
from .paths import ARTIFACTS_DIR, POSTER_CACHE_FILENAME, PROJECT_ROOT

TMDB_MOVIE_URL = "https://api.themoviedb.org/3/movie/{movie_id}"
DEFAULT_WORKERS = 8
REQUEST_TIMEOUT_SECONDS = 15
MAX_RETRIES = 4


class PosterFetchError(RuntimeError):
    """Raised when TMDB poster metadata cannot be fetched or cached."""


def _api_key_from_environment() -> str:
    """Read TMDB_API_KEY from the environment or the project's local .env file."""
    key = os.environ.get("TMDB_API_KEY", "").strip()
    if key:
        return key

    env_file = PROJECT_ROOT / ".env"
    if not env_file.is_file():
        return ""

    for raw_line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        name, separator, value = line.partition("=")
        if separator and name.strip() == "TMDB_API_KEY":
            return value.strip().strip('"').strip("'")
    return ""


def _normalize_poster_path(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    clean = value.strip()
    if not clean:
        return None
    return clean if clean.startswith("/") else f"/{clean}"


def _cache_path(cache_path: Path | str | None, artifacts_dir: Path | str | None) -> Path:
    if cache_path is not None:
        return Path(cache_path)
    base = Path(artifacts_dir) if artifacts_dir is not None else ARTIFACTS_DIR
    return base / POSTER_CACHE_FILENAME


def load_poster_paths(cache_path: Path | str | None = None) -> dict[str, str]:
    """Return the cached ``movie id -> poster_path`` mapping (nulls skipped)."""
    path = Path(cache_path) if cache_path is not None else _cache_path(None, None)
    if not path.is_file():
        return {}

    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PosterFetchError(f"Could not read poster cache '{path}': {exc}") from exc

    if not isinstance(document, dict):
        raise PosterFetchError(f"Poster cache '{path}' must contain a JSON object.")

    raw = document.get("poster_paths", document)
    if not isinstance(raw, dict):
        raise PosterFetchError(f"Poster cache '{path}' has an invalid poster_paths entry.")

    result: dict[str, str] = {}
    for movie_id, value in raw.items():
        poster_path = _normalize_poster_path(value)
        if poster_path:
            result[str(movie_id)] = poster_path
    return result


def _read_cache_document(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"source": "tmdb", "poster_paths": {}}
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PosterFetchError(f"Could not read poster cache '{path}': {exc}") from exc
    if not isinstance(document, dict):
        raise PosterFetchError(f"Poster cache '{path}' must contain a JSON object.")
    if "poster_paths" not in document:
        document = {"source": "tmdb", "poster_paths": document}
    return document


def _write_cache(path: Path, poster_paths: dict[str, str | None]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    def sort_key(item: tuple[str, Any]) -> tuple[int, str]:
        key = str(item[0])
        return (int(key), "") if key.isdigit() else (0, key)

    document = {
        "source": "tmdb",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "poster_paths": dict(sorted(poster_paths.items(), key=sort_key)),
    }
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    temp_path.replace(path)


def _fetch_poster_path(movie_id: int, api_key: str) -> str | None:
    """Request a single movie's poster_path from the TMDB API."""
    url = TMDB_MOVIE_URL.format(movie_id=movie_id)
    headers = {"Accept": "application/json", "User-Agent": "MovieMood/1.0"}

    # TMDB v4 API tokens are JWTs and use the Authorization header; v3 keys
    # are passed as the api_key query parameter.
    if api_key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {api_key}"
    else:
        url = f"{url}?{urllib.parse.urlencode({'api_key': api_key})}"

    delay = 1.0
    for attempt in range(MAX_RETRIES):
        request = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                payload = json.load(response)
            return _normalize_poster_path(payload.get("poster_path"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            if exc.code in (401, 403):
                raise PosterFetchError(
                    f"TMDB rejected the API key (HTTP {exc.code}). Check TMDB_API_KEY."
                ) from exc
            if exc.code == 429 or exc.code >= 500:
                if attempt == MAX_RETRIES - 1:
                    raise PosterFetchError(
                        f"TMDB request for movie {movie_id} failed with HTTP {exc.code}."
                    ) from exc
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                wait = float(retry_after) if retry_after and retry_after.isdigit() else delay
                time.sleep(wait)
                delay *= 2
                continue
            raise PosterFetchError(
                f"TMDB request for movie {movie_id} failed with HTTP {exc.code}."
            ) from exc
        except urllib.error.URLError as exc:
            if attempt == MAX_RETRIES - 1:
                raise PosterFetchError(
                    f"Could not reach TMDB for movie {movie_id}: {exc.reason}"
                ) from exc
            time.sleep(delay)
            delay *= 2
    return None


def fetch_poster_paths(
    movie_ids: Iterable[Any],
    api_key: str,
    cache_path: Path | str | None = None,
    workers: int = DEFAULT_WORKERS,
    force: bool = False,
    progress: bool = True,
) -> dict[str, str | None]:
    """Fetch and cache poster paths, skipping ids already present in the cache."""
    if not api_key:
        raise PosterFetchError("A TMDB API key is required to fetch poster paths.")

    path = _cache_path(cache_path, None)
    document = _read_cache_document(path)
    cached: dict[str, str | None] = dict(document.get("poster_paths", {}))

    unique_ids = sorted({int(mid) for mid in movie_ids if pd.notna(mid)})
    pending = [mid for mid in unique_ids if force or str(mid) not in cached]
    total = len(pending)

    if total == 0:
        if progress:
            print(f"Poster cache already covers all {len(unique_ids)} movies: {path}")
        return cached

    if progress:
        print(f"Fetching poster metadata for {total} of {len(unique_ids)} movies from TMDB...")

    completed = 0
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as executor:
        futures = {executor.submit(_fetch_poster_path, mid, api_key): mid for mid in pending}
        try:
            for future in as_completed(futures):
                movie_id = futures[future]
                cached[str(movie_id)] = future.result()
                completed += 1
                if completed % 100 == 0 or completed == total:
                    _write_cache(path, cached)
                    if progress:
                        print(f"  fetched {completed}/{total} poster paths")
        except Exception:
            _write_cache(path, cached)
            raise

    return cached


def attach_poster_paths_to_frame(
    movies: pd.DataFrame,
    poster_paths: dict[str, str],
) -> pd.DataFrame:
    """Return a copy of *movies* with a ``poster_path`` column joined by movie id."""
    updated = movies.copy()
    values: list[str | None] = []
    for movie_id in updated["id"]:
        key = str(int(movie_id)) if pd.notna(movie_id) else ""
        values.append(_normalize_poster_path(poster_paths.get(key)))
    updated["poster_path"] = pd.Series(values, index=updated.index, dtype="object")
    return updated


def attach_poster_paths_to_artifacts(
    directory: Path | str | None = None,
    cache_path: Path | str | None = None,
) -> int:
    """Join cached poster paths into ``movies.joblib`` without touching ML outputs.

    The joblib file is read only from the project's own artifact directory,
    which is generated locally by ``moviemood.build_artifacts``.
    """
    paths = artifact_paths(directory)
    target_dir = paths["metadata"].parent
    if not paths["movies"].is_file() or not paths["metadata"].is_file():
        raise PosterFetchError(
            f"Missing movie artifacts in '{target_dir}'. "
            "Run 'python -m moviemood.build_artifacts' first."
        )

    cache_file = _cache_path(cache_path, target_dir)
    poster_paths = load_poster_paths(cache_file)
    if not poster_paths:
        print(f"No poster paths found in {cache_file}; movies artifact left unchanged.")
        return 0

    movies = joblib.load(paths["movies"])
    updated = attach_poster_paths_to_frame(movies, poster_paths)
    matched = int(updated["poster_path"].notna().sum())

    joblib.dump(updated, paths["movies"], compress=3)

    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    metadata["movie_columns"] = list(updated.columns)
    metadata["poster_path_count"] = matched
    metadata["poster_metadata_updated_at"] = datetime.now(timezone.utc).isoformat()
    with paths["metadata"].open("w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)
        fh.write("\n")

    return matched


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Fetch TMDB poster paths (metadata only) and attach them to the "
            "MovieMood movies artifact without retraining TF-IDF or cosine similarity."
        )
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=ARTIFACTS_DIR,
        help="Directory containing saved artifacts (default: <project root>/artifacts)",
    )
    parser.add_argument(
        "--cache",
        type=Path,
        default=None,
        help="Path to the poster_paths.json cache (default: <artifacts dir>/poster_paths.json)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Concurrent TMDB requests (default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Refetch poster paths even if they are already cached",
    )
    parser.add_argument(
        "--attach-only",
        action="store_true",
        help="Skip TMDB requests and only attach cached poster paths to movies.joblib",
    )
    args = parser.parse_args(argv)

    paths = artifact_paths(args.artifacts_dir)
    cache_file = _cache_path(args.cache, args.artifacts_dir)

    try:
        if not args.attach_only:
            api_key = _api_key_from_environment()
            if not api_key:
                parser.error(
                    "TMDB_API_KEY is not set. Add TMDB_API_KEY=your_key to a local "
                    ".env file or set the environment variable, then run again."
                )
            if not paths["movies"].is_file():
                parser.error(
                    f"Missing {paths['movies']}. Run 'python -m moviemood.build_artifacts' first."
                )
            movies = joblib.load(paths["movies"])
            fetch_poster_paths(
                movies["id"],
                api_key,
                cache_path=cache_file,
                workers=args.workers,
                force=args.force,
            )

        matched = attach_poster_paths_to_artifacts(args.artifacts_dir, cache_file)
    except PosterFetchError as exc:
        parser.error(str(exc))

    print(
        f"Attached poster paths for {matched} movies -> {paths['movies']} "
        f"(cache: {cache_file})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
