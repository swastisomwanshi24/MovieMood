import { useState } from "react";
import { buildPosterUrl } from "../utils/poster";

function formatOverview(text) {
  if (typeof text !== "string") {
    return "";
  }
  const clean = text.trim();
  if (!clean) {
    return "";
  }
  return clean.charAt(0).toUpperCase() + clean.slice(1);
}

function MovieCredits({ movie, featured = false }) {
  const cast = Array.isArray(movie.cast)
    ? movie.cast.filter((name) => typeof name === "string" && name.trim())
    : [];
  const directors = Array.isArray(movie.directors)
    ? movie.directors.filter((name) => typeof name === "string" && name.trim())
    : [];

  if (cast.length === 0 && directors.length === 0) {
    return null;
  }

  const valueClass = `min-w-0 text-sm leading-6 text-cream-200/85 ${
    featured ? "sm:text-base sm:leading-7" : ""
  }`;

  return (
    <dl
      className={`mt-4 space-y-1.5 border-t border-white/5 pt-4 ${
        featured ? "sm:mt-5" : ""
      }`}
    >
      {cast.length > 0 ? (
        <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
          <dt className="text-[10px] font-extrabold uppercase tracking-[0.16em] text-gold-300/80">
            Cast
          </dt>
          <dd className={valueClass}>{cast.join(", ")}</dd>
        </div>
      ) : null}
      {directors.length > 0 ? (
        <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
          <dt className="text-[10px] font-extrabold uppercase tracking-[0.16em] text-gold-300/80">
            {directors.length === 1 ? "Director" : "Directors"}
          </dt>
          <dd className={valueClass}>{directors.join(", ")}</dd>
        </div>
      ) : null}
    </dl>
  );
}

function MovieArtwork({ movie, rank, featured = false }) {
  const [failedPosterUrl, setFailedPosterUrl] = useState(null);
  const posterUrl = buildPosterUrl(movie.poster_path);

  if (posterUrl && failedPosterUrl !== posterUrl) {
    return (
      <div className="relative h-full w-full overflow-hidden bg-ink-950">
        <img
          src={posterUrl}
          alt=""
          aria-hidden="true"
          className="absolute inset-0 h-full w-full scale-110 object-cover opacity-40 blur-2xl"
          loading="lazy"
        />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-ink-950/75 via-ink-950/15 to-transparent" />
        <img
          src={posterUrl}
          alt={`Poster for ${movie.title}`}
          onError={() => setFailedPosterUrl(posterUrl)}
          className="relative h-full w-full object-contain drop-shadow-[0_20px_40px_rgba(0,0,0,0.55)]"
          loading="lazy"
        />
      </div>
    );
  }

  const hue = (Number(movie.id || 1) * 47) % 360;
  const displayRank = String(rank).padStart(2, "0");

  return (
    <div
      className="relative flex h-full w-full flex-col justify-between overflow-hidden"
      style={{
        background: `radial-gradient(circle at 22% 18%, hsl(${hue} 38% 24%), #0d0d13 68%)`,
      }}
      aria-hidden="true"
    >
      <div className="film-perforations pointer-events-none absolute inset-y-0 left-0 w-2 opacity-50" />
      <div className="film-perforations pointer-events-none absolute inset-y-0 right-0 w-2 opacity-50" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-ink-950/85 via-transparent to-black/10" />

      <div
        className={`relative flex h-full flex-col justify-between ${
          featured ? "p-7 sm:p-9" : "p-5"
        }`}
      >
        <div className="flex items-center justify-between text-[10px] font-extrabold uppercase tracking-[0.22em] text-cream-200/70">
          <span>MovieMood</span>
          <span className="rounded-full border border-white/15 bg-ink-950/30 px-2.5 py-1 text-cream-100/80">
            #{displayRank}
          </span>
        </div>

        <div>
          <span
            className={`block font-display leading-none text-gold-300/35 ${
              featured ? "text-8xl" : "text-6xl"
            }`}
          >
            {displayRank}
          </span>
          <p
            className={`mt-2 line-clamp-2 font-display leading-[0.95] tracking-wide text-cream-50 ${
              featured ? "text-5xl sm:text-6xl" : "text-4xl"
            }`}
          >
            {movie.title}
          </p>
        </div>
      </div>
    </div>
  );
}

export default function MovieCard({
  movie,
  rank,
  featured = false,
  hideSimilarity = false,
}) {
  const year = movie.release_year ?? "Year N/A";
  const genres = Array.isArray(movie.genres) ? movie.genres : [];
  const overview = formatOverview(movie.overview);
  const rawScore = Number(movie.score);
  const scorePct = Number.isFinite(rawScore)
    ? Math.round(Math.max(0, Math.min(1, rawScore)) * 100)
    : 0;
  const scoreWidth = `${Math.max(4, scorePct)}%`;

  if (featured) {
    return (
      <article className="group relative overflow-hidden rounded-[2rem] border border-gold-400/20 bg-gradient-to-br from-ink-850 via-ink-900 to-ink-950 p-4 transition duration-300 hover:border-gold-400/40 hover:shadow-2xl hover:shadow-black/50 sm:p-5 lg:p-6">
        <div className="grid gap-6 lg:grid-cols-[0.85fr_1.15fr] lg:items-stretch">
          <div className="relative min-h-72 overflow-hidden rounded-[1.5rem] border border-white/10 lg:min-h-0">
            <MovieArtwork movie={movie} rank={rank} featured />
          </div>

          <div className="flex min-w-0 flex-col py-1 lg:py-2 lg:pr-2">
            <div className="flex flex-wrap items-center gap-3">
              <span className="rounded-full bg-gold-400 px-3 py-1 text-[10px] font-extrabold uppercase tracking-[0.18em] text-ink-950">
                Top match
              </span>
              <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-cream-500">
                Pick {String(rank).padStart(2, "0")}
              </span>
            </div>

            <h3 className="mt-4 break-words font-display text-5xl leading-[0.92] tracking-wide text-cream-50 sm:text-6xl">
              {movie.title}
            </h3>
            <p className="mt-3 text-xs font-bold uppercase tracking-[0.2em] text-gold-300/90">
              {year}
            </p>

            {genres.length > 0 ? (
              <div className="mt-4 flex flex-wrap gap-2">
                {genres.map((genre) => (
                  <span
                    key={genre}
                    className="rounded-full border border-gold-400/20 bg-gold-400/[0.07] px-3 py-1 text-[10px] font-bold uppercase tracking-[0.12em] text-gold-200/90 capitalize"
                  >
                    {genre}
                  </span>
                ))}
              </div>
            ) : null}

            <MovieCredits movie={movie} featured />

            <p className="mt-5 line-clamp-5 text-base leading-7 text-cream-200/75 sm:text-lg sm:leading-8">
              {overview || "No overview is available for this title."}
            </p>

            {hideSimilarity ? null : (
              <div className="mt-auto pt-7">
                <div className="flex items-end justify-between gap-4">
                  <div>
                    <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-cream-500">
                      Similarity score
                    </p>
                    <p className="mt-1 text-xs leading-5 text-cream-400">
                      Closeness to your starting film in content space
                    </p>
                  </div>
                  <p className="font-display text-5xl leading-none tracking-wide text-gold-300">
                    {scorePct}%
                  </p>
                </div>
                <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-gold-600 via-gold-400 to-gold-200 transition-all duration-700"
                    style={{ width: scoreWidth }}
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      </article>
    );
  }

  return (
    <article className="group flex h-full flex-col overflow-hidden rounded-3xl border border-white/10 bg-ink-900/70 transition duration-300 hover:-translate-y-1 hover:border-gold-400/35 hover:shadow-2xl hover:shadow-black/50">
      <div className="relative aspect-[16/10] overflow-hidden border-b border-white/5">
        <div className="h-full w-full transition duration-500 group-hover:scale-[1.02]">
          <MovieArtwork movie={movie} rank={rank} />
        </div>
        {hideSimilarity ? null : (
          <span className="absolute right-3 top-3 rounded-full border border-white/10 bg-ink-950/75 px-2.5 py-1 text-[10px] font-extrabold uppercase tracking-[0.14em] text-gold-200 backdrop-blur-md">
            Match {scorePct}%
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h3 className="break-words font-display text-3xl leading-none tracking-wide text-cream-50">
              {movie.title}
            </h3>
            <p className="mt-2 text-[10px] font-bold uppercase tracking-[0.2em] text-cream-400">
              {year}
            </p>
          </div>
          <span className="shrink-0 rounded-full border border-white/10 bg-white/[0.03] px-2.5 py-1 text-[10px] font-extrabold uppercase tracking-[0.14em] text-cream-400">
            #{String(rank).padStart(2, "0")}
          </span>
        </div>

        {genres.length > 0 ? (
          <div className="mt-4 flex flex-wrap gap-1.5">
            {genres.slice(0, 4).map((genre) => (
              <span
                key={genre}
                className="rounded-full border border-gold-400/15 bg-gold-400/[0.06] px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.1em] text-gold-200/85 capitalize"
              >
                {genre}
              </span>
            ))}
          </div>
        ) : null}

        <MovieCredits movie={movie} />

        <p className="mt-4 line-clamp-4 text-base leading-7 text-cream-200/75">
          {overview || "No overview is available for this title."}
        </p>

        {hideSimilarity ? null : (
          <div className="mt-auto pt-5">
            <div className="flex items-center justify-between text-[10px] font-extrabold uppercase tracking-[0.18em] text-cream-500">
              <span>Similarity</span>
              <span className="text-gold-300">{scorePct}%</span>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-gradient-to-r from-gold-600 via-gold-400 to-gold-200 transition-all duration-700"
                style={{ width: scoreWidth }}
              />
            </div>
          </div>
        )}
      </div>
    </article>
  );
}
