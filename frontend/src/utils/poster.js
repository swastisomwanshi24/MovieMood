export const TMDB_POSTER_BASE_URL = "https://image.tmdb.org/t/p/w500";

/**
 * Build a full TMDB poster URL from a backend poster_path value.
 * Returns null when no usable poster path is available.
 */
export function buildPosterUrl(posterPath) {
  if (typeof posterPath !== "string") {
    return null;
  }

  const cleanPath = posterPath.trim().replace(/^\/+/, "");
  if (!cleanPath) {
    return null;
  }

  return `${TMDB_POSTER_BASE_URL}/${cleanPath}`;
}
