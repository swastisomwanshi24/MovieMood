"""FastAPI backend for MovieMood recommendations.

The API loads precomputed artifacts once at startup and delegates all
recommendation work to ``moviemood.recommender``. It never runs the ML
pipeline or recalculates TF-IDF/cosine similarity.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from moviemood.artifacts import ArtifactError
from moviemood.recommender import (
    AmbiguousMovieTitleError,
    InvalidSearchQueryError,
    MovieNotFoundError,
    MovieRecommender,
    PersonNotFoundError,
    SearchNotFoundError,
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
    cast: list[str] = Field(
        default_factory=list,
        description="Top-billed cast names stored in the processed movie data",
    )
    directors: list[str] = Field(
        default_factory=list,
        description="Director name(s) stored in the processed movie data",
    )
    overview: str = Field(
        default="",
        description="Processed movie overview stored in the artifact",
    )
    poster_path: str | None = Field(
        default=None,
        description="TMDB poster path (append to https://image.tmdb.org/t/p/w500/), or null",
    )
    score: float = Field(description="Cosine similarity score to the requested movie")


class MatchedPerson(BaseModel):
    """An actor or director matched from the credits dataset."""

    name: str = Field(description="Display name from the credits dataset")
    role: Literal["actor", "director"] = Field(
        description="Whether the person was matched as cast or director"
    )
    movie_count: int = Field(
        description="Number of matching films combined into the profile"
    )


class SearchAlternative(BaseModel):
    """Another exact interpretation matched by the same query."""

    search_type: Literal["movie", "actor", "director"] = Field(
        description="Search type for this alternative"
    )
    name: str = Field(description="Matched movie title or person name")
    movie_count: int = Field(
        description="Number of movies matched by this interpretation"
    )


class RecommendationResponse(BaseModel):
    """Response body for the recommendation endpoint."""

    query: str = Field(
        description="Movie title, actor name, or director name supplied by the caller"
    )
    search_type: Literal["movie", "actor", "director"] = Field(
        description="Detected or explicitly requested search type"
    )
    resolved_movie: MovieInfo | None = Field(
        default=None,
        description="Exact dataset movie matched to a title query; null for person searches",
    )
    matched_person: MatchedPerson | None = Field(
        default=None,
        description="Matched actor or director; null for movie-title searches",
    )
    alternatives: list[SearchAlternative] = Field(
        default_factory=list,
        description="Other exact matches for ambiguous names (title vs actor/director)",
    )
    recommendations: list[RecommendedMovie] = Field(
        description="Top 5 recommended movies"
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


@app.get(
    "/recommend/{movie_title:path}",
    response_model=RecommendationResponse,
    summary="Get movie recommendations by title, actor, or director",
    responses={
        400: {"description": "Invalid or empty search query"},
        404: {"description": "No matching movie, actor, or director was found"},
        409: {"description": "Duplicate movie title requires year or movie_id"},
    },
)
def recommend_movies(
    movie_title: str,
    request: Request,
    year: int | None = Query(
        default=None,
        description="Release year to disambiguate duplicate movie titles",
    ),
    movie_id: int | None = Query(
        default=None,
        description="TMDB movie ID to disambiguate duplicate movie titles",
    ),
    search_type: Literal["auto", "movie", "actor", "director"] = Query(
        default="auto",
        description=(
            "Search mode. Auto prefers exact movie titles, then actors and "
            "directors. Use movie, actor, or director to force an interpretation."
        ),
    ),
) -> RecommendationResponse:
    """Return the top 5 movies for a title, actor, or director search."""
    recommender = get_recommender(request)

    try:
        result = recommender.search(
            movie_title,
            year=year,
            movie_id=movie_id,
            search_type=search_type,
            n=5,
            print_results=False,
        )
    except InvalidSearchQueryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (MovieNotFoundError, PersonNotFoundError, SearchNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AmbiguousMovieTitleError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    resolved_movie = (
        MovieInfo(**result["resolved_movie"])
        if result["resolved_movie"] is not None
        else None
    )
    matched_person = (
        MatchedPerson(**result["matched_person"])
        if result["matched_person"] is not None
        else None
    )

    return RecommendationResponse(
        query=movie_title,
        search_type=result["search_type"],
        resolved_movie=resolved_movie,
        matched_person=matched_person,
        alternatives=[
            SearchAlternative(**item) for item in result["alternatives"]
        ],
        recommendations=[
            RecommendedMovie(**item) for item in result["recommendations"]
        ],
    )
