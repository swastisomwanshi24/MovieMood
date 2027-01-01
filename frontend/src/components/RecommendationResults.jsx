import MovieCard from "./MovieCard";
import { SparkIcon } from "./Icons";

const SEARCH_TYPE_LABELS = {
  movie: "Movie",
  actor: "Actor",
  director: "Director",
};

export default function RecommendationResults({
  result,
  onSearchAlternative,
}) {
  const recommendations = Array.isArray(result.recommendations)
    ? result.recommendations
    : [];

  if (recommendations.length === 0) {
    return (
      <div className="rounded-[2rem] border border-white/10 bg-ink-900/70 p-8 text-center">
        <h2 className="font-display text-4xl tracking-wide text-cream-50">
          No matches returned
        </h2>
        <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-cream-400">
          The service did not return any recommendations for this search. Try
          another movie, actor or director.
        </p>
      </div>
    );
  }

  const [topPick, ...otherPicks] = recommendations;
  const searchType = result.search_type || "movie";
  const resolvedMovie = result.resolved_movie;
  const matchedPerson = result.matched_person;
  const alternatives = Array.isArray(result.alternatives)
    ? result.alternatives
    : [];
  const subjectName =
    searchType === "movie"
      ? resolvedMovie?.title || result.query
      : matchedPerson?.name || result.query;
  const filmCount = matchedPerson?.movie_count ?? 0;
  const filmWord = filmCount === 1 ? "film" : "films";
  const searchTypeLabel = SEARCH_TYPE_LABELS[searchType] || "Movie";
  const isMovieSearch = searchType === "movie";
  const roleVerb = searchType === "director" ? "directed by" : "featuring";

  return (
    <div className="animate-rise">
      <div className="mb-8 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <p className="text-[11px] font-extrabold uppercase tracking-[0.24em] text-gold-400">
            Curated for your mood
          </p>
          <h2 className="mt-3 break-words font-display text-4xl leading-[0.95] tracking-wide text-cream-50 sm:text-6xl">
            {isMovieSearch
              ? "Because you liked"
              : searchType === "director"
                ? "Directed by"
                : "Starring"}{" "}
            <span className="text-gold-300">{subjectName}</span>
          </h2>
          {isMovieSearch ? (
            <p className="mt-4 max-w-2xl text-sm leading-6 text-cream-400">
              Your starting film:{" "}
              <span className="font-semibold text-cream-200">
                {resolvedMovie?.title || result.query}
                {resolvedMovie?.release_year
                  ? ` (${resolvedMovie.release_year})`
                  : ""}
              </span>
              . The titles below sit closest to it in the MovieMood content
              signature.
            </p>
          ) : (
            <p className="mt-4 max-w-2xl text-sm leading-6 text-cream-400">
              {recommendations.length < filmCount
                ? `Showing ${recommendations.length} of ${filmCount} ${filmWord} ${roleVerb} `
                : `${filmCount} ${filmWord} ${roleVerb} `}
              <span className="font-semibold text-cream-200">
                {matchedPerson?.name || result.query}
              </span>
              , newest first.
            </p>
          )}

          {alternatives.length > 0 ? (
            <div className="mt-5 flex flex-wrap items-center gap-2">
              <span className="mr-1 text-[10px] font-extrabold uppercase tracking-[0.2em] text-cream-500">
                Also matches
              </span>
              {alternatives.map((alternative) => {
                const alternativeLabel =
                  SEARCH_TYPE_LABELS[alternative.search_type] || "Movie";
                return (
                  <button
                    key={`${alternative.search_type}-${alternative.name}`}
                    type="button"
                    onClick={() =>
                      onSearchAlternative?.(
                        alternative.name,
                        alternative.search_type
                      )
                    }
                    title={`Search "${alternative.name}" as ${alternativeLabel}`}
                    className="cursor-pointer rounded-full border border-white/10 bg-white/[0.025] px-3 py-1.5 text-xs font-semibold text-cream-300 transition hover:border-gold-400/35 hover:bg-gold-400/10 hover:text-gold-200"
                  >
                    Search as {alternativeLabel}
                  </button>
                );
              })}
            </div>
          ) : null}
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2 self-start sm:self-auto">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.035] px-4 py-2 text-[10px] font-extrabold uppercase tracking-[0.18em] text-cream-400">
            Detected: <span className="text-gold-200">{searchTypeLabel}</span>
          </div>
          <div className="inline-flex items-center gap-2 rounded-full border border-gold-400/20 bg-gold-400/[0.07] px-4 py-2 text-[10px] font-extrabold uppercase tracking-[0.18em] text-gold-200">
            <SparkIcon className="h-3.5 w-3.5" />
            {recommendations.length} matches
          </div>
        </div>
      </div>

      <MovieCard
        movie={topPick}
        rank={1}
        featured
        hideSimilarity={!isMovieSearch}
      />

      {otherPicks.length > 0 ? (
        <div className="mt-5 grid gap-5 sm:grid-cols-2">
          {otherPicks.map((movie, index) => (
            <MovieCard
              key={movie.id}
              movie={movie}
              rank={index + 2}
              hideSimilarity={!isMovieSearch}
            />
          ))}
        </div>
      ) : null}
    </div>
  );
}
