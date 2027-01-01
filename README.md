# MovieMood

**Find your next favorite film by mood, not endless scrolling.**

MovieMood is a full-stack, content-based movie discovery application. Search for a movie title, an actor, or a director, and MovieMood turns that single query into a short, curated list of films that match the mood and creative signature behind it.

Built on the TMDB 5,000 Movies and Credits datasets, MovieMood combines a weighted TF-IDF recommendation engine with a modern React interface featuring an animated poster-wall hero, rich movie cards, and live poster artwork.

---

## What MovieMood Does

Instead of relying on star ratings or crowd behavior, MovieMood looks at what a film is actually made of:

- **Genres**
- **Keywords**
- **Top-billed cast**
- **Director**
- **Overview**

These features are weighted, vectorized with TF-IDF, and compared using cosine similarity. One search bar understands all three kinds of queries and automatically detects what you typed:

| Search type | Example | What you get |
| --- | --- | --- |
| **Movie title** | `Toy Story` | The 5 closest films by content similarity, excluding the starting film |
| **Actor** | `Tom Hanks` | Up to 5 films featuring that actor, newest first |
| **Director** | `Christopher Nolan` | Up to 5 films directed by that director, newest first |

### Example searches

- **Toy Story** → *Toy Story 2*, *Toy Story 3*, *Cars 2*, *A Bug's Life*, *Cars*
- **Tom Hanks** → *Bridge of Spies*, *Saving Mr. Banks*, *Captain Phillips*, *Cloud Atlas*, *Larry Crowne*
- **Christopher Nolan** → *Interstellar*, *The Dark Knight Rises*, *Inception*, *The Dark Knight*, *The Prestige*

---

## Features

### Unified, intelligent search
- One search bar for movie titles, actors, and directors.
- Case-insensitive and whitespace tolerant.
- Automatically detects whether the query is a movie, actor, or director.
- Shows alternative interpretations when a query matches multiple categories (for example, a movie title that is also a person's name), with one-click buttons to switch.
- Friendly error messages for invalid, empty, or unmatched searches.
- Optional release year input to disambiguate duplicate movie titles; it only affects movie-title searches.

### Content-based movie recommendations
- Weighted TF-IDF features: genres (4x), director (3x), keywords (2x), top cast (1x), and overview (1x).
- Cosine similarity matrix across 4,803 movies.
- Top 5 recommendations excluding the seed movie, with a visible similarity percentage.
- Existing artifact/vectorizer/similarity pipeline is reused at runtime—no retraining or recomputation on requests.

### Actor and director filmographies
- Uses a dedicated full-cast and director index built from the original TMDB credits dataset, so even actors outside the top-3 cast tags are searchable.
- Returns the person's own films, newest first, limited to 5.
- Handles people with fewer than 5 films gracefully.
- Safely handles missing cast or director information.

### Rich, cinematic frontend
- Animated hero poster wall with seamless scrolling columns.
- Real TMDB poster artwork in recommendation cards, with a stylized fallback when artwork is unavailable.
- Cards show title, release year, genres, cast, director(s), overview, and similarity score (for movie-title searches).
- Animated cycling search placeholder covering movie, actor, and director searches.
- Suggested searches including classic films, an actor, and a director.
- Responsive dark, gold-accented design with reduced-motion accessibility support.

---

## How It Works

1. **Data preparation** — Movie metadata and credits are loaded from the TMDB CSVs. Genres, keywords, top 3 cast members, directors, and overview text are normalized and combined into weighted tags.
2. **Vectorization & similarity** — A TF-IDF vectorizer (up to 5,000 features, English stop words) transforms the tags, and a cosine similarity matrix is computed between all 4,803 movies.
3. **Person indexing** — A compact lookup index is built from the full credits dataset for all actors and directors, mapping normalized names to their movie IDs.
4. **Poster metadata** — Optional TMDB API lookup stores only `poster_path` metadata in a cached JSON file and attaches it to the movie artifact. Images are loaded directly from TMDB's image CDN by the frontend.
5. **Runtime** — FastAPI loads the saved artifacts once at startup. Movie-title searches rank the similarity row; actor/director searches return the matched filmography; the React app renders the results.

All generated artifacts live in `artifacts/` and are ignored by Git. The backend never runs the ML pipeline or recalculates TF-IDF/cosine similarity during a request.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 19, Vite 8, Tailwind CSS 4, JavaScript (ES modules) |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Pydantic |
| **Machine Learning / Data** | scikit-learn, pandas, NumPy, joblib |
| **Data Source** | TMDB 5000 Movies & Credits datasets |
| **Poster Metadata** | TMDB API (optional, only when rebuilding poster paths) |

---

## Project Structure

```text
MovieMood/
├── backend/
│   └── main.py                 # FastAPI app, response models, /recommend endpoint
├── moviemood/
│   ├── pipeline.py             # Feature engineering, TF-IDF, cosine similarity
│   ├── recommender.py          # Search resolution and recommendation logic
│   ├── people.py               # Full-cast and director search index
│   ├── posters.py              # Optional TMDB poster-path lookup and attachment
│   ├── artifacts.py            # Artifact loading, saving, and validation
│   ├── build_artifacts.py      # CLI to rebuild ML artifacts
│   └── paths.py                # Project-relative file paths
├── frontend/
│   ├── src/
│   │   ├── api/                # Backend API client
│   │   ├── hooks/              # Search/recommendation state hook
│   │   ├── components/         # Hero, SearchBar, MovieCard, results, etc.
│   │   ├── data/               # Curated hero poster list
│   │   └── utils/              # Poster URL helper
│   ├── package.json
│   └── vite.config.js
├── artifacts/                  # Generated artifacts (gitignored)
├── tmdb_5000_movies.csv
├── tmdb_5000_credits.csv
├── tests.ipynb                 # Original experimentation notebook
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 20+** and npm
- **TMDB API read token/key** — optional, only needed if you want to fetch poster metadata when rebuilding artifacts

### 1. Set up the backend

```bash
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies and build the artifacts:

```bash
pip install -r requirements.txt
python -m moviemood.build_artifacts
python -m moviemood.people
```

`moviemood.build_artifacts` creates the processed movie data, TF-IDF vectorizer, and similarity matrix in `artifacts/`. `moviemood.people` creates the full-cast and director index (the backend will also build it automatically on first startup if it is missing).

#### Optional: fetch poster artwork

To populate `poster_path` metadata for movie cards, create a local `.env` file in the project root:

```env
TMDB_API_KEY=your_tmdb_api_read_token
```

Then fetch and attach poster paths:

```bash
python -m moviemood.posters
```

This only fetches small metadata values—no images are downloaded. `.env` is gitignored and never committed.

### 2. Start the backend

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Interactive API docs are available at <http://127.0.0.1:8000/docs>.

> On Windows, if you encounter console encoding issues with special characters, run `python -X utf8 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`.

### 3. Start the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

The frontend defaults to `http://127.0.0.1:8000` for API requests. To point it at a different backend, add a `frontend/.env` file:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Build for production:

```bash
npm run build
```

---

## API Reference

### `GET /recommend/{movie_title}`

Returns recommendations or a person's filmography. The path parameter accepts a movie title, actor name, or director name.

**Query parameters**

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `search_type` | `auto`, `movie`, `actor`, `director` | `auto` | Force a query interpretation; `auto` prefers exact movie titles, then actors/directors |
| `year` | integer | — | Release year used to disambiguate duplicate movie titles |
| `movie_id` | integer | — | TMDB movie ID used to disambiguate duplicate movie titles |

**Example requests**

```bash
curl "http://127.0.0.1:8000/recommend/Toy%20Story"
curl "http://127.0.0.1:8000/recommend/Tom%20Hanks"
curl "http://127.0.0.1:8000/recommend/Christopher%20Nolan"
curl "http://127.0.0.1:8000/recommend/Jackie%20Brown?search_type=actor"
```

**Example response (abbreviated)**

```json
{
  "query": "Toy Story",
  "search_type": "movie",
  "resolved_movie": {
    "id": 862,
    "title": "Toy Story",
    "release_year": 1995
  },
  "matched_person": null,
  "alternatives": [],
  "recommendations": [
    {
      "id": 863,
      "title": "Toy Story 2",
      "release_year": 1999,
      "genres": ["Animation", "Comedy", "Family"],
      "cast": ["Tom Hanks", "Tim Allen", "Joan Cusack"],
      "directors": ["John Lasseter"],
      "overview": "...",
      "poster_path": "/...",
      "score": 0.614326
    }
  ]
}
```

**Response fields**

- `query` — original search text.
- `search_type` — detected or requested type: `movie`, `actor`, or `director`.
- `resolved_movie` — matched movie metadata for movie-title searches; `null` otherwise.
- `matched_person` — matched person's name, role, and `movie_count` for actor/director searches; `null` otherwise.
- `alternatives` — other exact interpretations available to switch to.
- `recommendations` — up to 5 movie cards with `id`, `title`, `release_year`, `genres`, `cast`, `directors`, `overview`, `poster_path`, and `score`.

**Status codes**

- `400` — empty or invalid search query.
- `404` — no matching movie, actor, or director was found.
- `409` — duplicate movie title requires `year` or `movie_id` to disambiguate.
- `422` — invalid query parameter value.

---

## Data & Artifacts

Artifacts are generated locally in `artifacts/` and ignored by Git:

| File | Purpose |
| --- | --- |
| `movies.joblib` | Processed movie rows, tags, metadata, and `poster_path` |
| `tfidf_vectorizer.joblib` | Fitted TF-IDF vectorizer |
| `similarity_matrix.joblib` | 4,803 × 4,803 cosine similarity matrix |
| `metadata.json` | Artifact build metadata and feature weights |
| `people_index.joblib` | Full-cast and director search lookup |
| `poster_paths.json` | Cached TMDB poster paths |

The included datasets cover 4,803 movies, with full cast credits and directors indexed for person searches.

---

## Notes & Troubleshooting

- **VS Code warning `Unknown at rule @theme` in `frontend/src/index.css`**: this is a harmless warning from VS Code's built-in CSS linter, which does not yet recognize Tailwind CSS v4's `@theme` directive. Tailwind processes it correctly during build. To silence it, add `.vscode/settings.json` with:

  ```json
  {
    "css.lint.unknownAtRules": "ignore"
  }
  ```

- **Frontend cannot reach the backend**: make sure Uvicorn is running on port `8000` and matches `VITE_API_BASE_URL` if you customized it.
- **Missing artifacts**: run `python -m moviemood.build_artifacts` before starting the backend (and `python -m moviemood.people` if you want to prebuild the person index).
- **Poster images missing**: run `python -m moviemood.posters` with a valid `TMDB_API_KEY` in `.env`. Missing artwork otherwise falls back to the built-in stylized poster card.
- **Duplicate movie titles**: add a release year (or use `movie_id` in the API) to select the intended film.

---

## Acknowledgment

MovieMood uses the TMDB 5000 Movies and Credits datasets for content-based recommendations and TMDB poster metadata for artwork. This product uses the TMDB API but is not endorsed or certified by TMDB.
