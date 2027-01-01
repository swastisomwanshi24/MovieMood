"""FastAPI backend for MovieMood recommendations.

The API loads precomputed artifacts once at startup and delegates all
recommendation work to ``moviemood.recommender``. It never runs the ML
pipeline or recalculates TF-IDF/cosine similarity.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from moviemood.artifacts import ArtifactError
from moviemood.recommender import (
    AmbiguousMovieTitleError,
    InvalidMovieTitleError,
    MovieNotFoundError,
    MovieRecommender,
    load_recommender,
)


class MovieInfo(BaseModel):
    """Basic details for a movie."""

    id: int = Field(description="TMDB movie ID")
    title: str = Field(description="Movie title")
    release_year: int | None = Field(
        default=None,
        description="Release year, or null if unavailable",
    )


class RecommendedMovie(MovieInfo):
    """A recommended movie with its features and similarity score."""

    genres: list[str] = Field(
        default_factory=list,
        description="Genres stored in the processed movie data",
    )
    overview: str = Field(
        default="",
        description="Processed movie overview stored in the artifact",
    )
    score: float = Field(description="Cosine similarity score to the requested movie")


class RecommendationResponse(BaseModel):
    """Response body for the recommendation endpoint."""

    query: str = Field(description="Movie title supplied by the caller")
    resolved_movie: MovieInfo = Field(
        description="Exact dataset movie matched to the requested title"
    )
    recommendations: list[RecommendedMovie] = Field(
        description="Top 5 most similar movies"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load saved artifacts once when the server starts."""
    try:
        app.state.recommender = load_recommender()
    except ArtifactError as exc:
        raise RuntimeError(
            f"Could not load MovieMood artifacts: {exc}"
        ) from exc
    yield


app = FastAPI(
    title="MovieMood API",
    description=(
        "Content-based movie recommendations served from precomputed "
        "MovieMood artifacts."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Allow local React development servers from any localhost/127.0.0.1 port.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_recommender(request: Request) -> MovieRecommender:
    """Return the recommender loaded during application startup."""
    recommender = getattr(request.app.state, "recommender", None)
    if recommender is None:
        raise HTTPException(
            status_code=503,
            detail="Recommendation engine is not loaded yet.",
        )
    return recommender


def _release_year(row: pd.Series) -> int | None:
    """Convert a DataFrame release year to a JSON-friendly int or None."""
    if pd.notna(row["release_year"]):
        return int(row["release_year"])
    return None


@app.get(
    "/recommend/{movie_title:path}",
    response_model=RecommendationResponse,
    summary="Get movie recommendations",
    responses={
        400: {"description": "Invalid or empty movie title"},
        404: {"description": "Movie title was not found"},
        409: {"description": "Duplicate title requires year or movie_id"},
    },
)
def recommend_movies(
    movie_title: str,
    request: Request,
    year: int | None = Query(
        default=None,
        description="Release year to disambiguate duplicate titles",
    ),
    movie_id: int | None = Query(
        default=None,
        description="TMDB movie ID to disambiguate duplicate titles",
    ),
) -> RecommendationResponse:
    """Return the top 5 movies most similar to *movie_title*."""
    recommender = get_recommender(request)

    try:
        movie_position = recommender.resolve_movie(
            movie_title,
            year=year,
            movie_id=movie_id,
        )
        recommendations = recommender.recommend(
            movie_title,
            year=year,
            movie_id=movie_id,
            n=5,
            print_results=False,
        )
    except InvalidMovieTitleError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MovieNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AmbiguousMovieTitleError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    matched_row = recommender.movies.iloc[movie_position]
    resolved_movie = MovieInfo(
        id=int(matched_row["id"]),
        title=matched_row["title"],
        release_year=_release_year(matched_row),
    )

    return RecommendationResponse(
        query=movie_title,
        resolved_movie=resolved_movie,
        recommendations=[RecommendedMovie(**item) for item in recommendations],
    )
