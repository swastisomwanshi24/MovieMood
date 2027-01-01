export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(message, status = 0, detail = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

function encodeQuery(query) {
  // Keep "/" readable because the FastAPI route uses the :path converter,
  // and encode characters such as spaces, "?", "#" and "%".
  return encodeURIComponent(query).replace(/%2F/gi, "/");
}

export async function getRecommendations(
  query,
  { year = "", movieId = null, searchType = "auto", signal } = {}
) {
  const cleanQuery = query.trim();

  if (!cleanQuery) {
    throw new ApiError("Enter a movie, actor, or director to search.", 400);
  }

  const params = new URLSearchParams();
  const cleanYear = String(year).trim();

  if (cleanYear) {
    params.set("year", cleanYear);
  }
  if (movieId !== null && movieId !== undefined && movieId !== "") {
    params.set("movie_id", String(movieId));
  }
  if (searchType && searchType !== "auto") {
    params.set("search_type", searchType);
  }

  const queryString = params.toString();
  const url = `${API_BASE_URL}/recommend/${encodeQuery(cleanQuery)}${
    queryString ? `?${queryString}` : ""
  }`;

  let response;

  try {
    response = await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal,
    });
  } catch (error) {
    if (error?.name === "AbortError") {
      throw error;
    }
    throw new ApiError(
      "We couldn't reach the MovieMood service. Make sure the FastAPI backend is running and try again.",
      0
    );
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail =
      typeof payload?.detail === "string" ? payload.detail : null;

    if (response.status === 404) {
      const yearNote = cleanYear ? ` (${cleanYear})` : "";
      throw new ApiError(
        `We couldn't find a movie, actor, or director matching "${cleanQuery}"${yearNote}. Check the spelling${
          cleanYear ? " or release year" : ""
        } and try again.`,
        response.status,
        detail
      );
    }

    if (response.status === 409) {
      throw new ApiError(
        "That title matches more than one movie. Add a release year to choose the exact film.",
        response.status,
        detail
      );
    }

    if (response.status === 422) {
      throw new ApiError(
        "Some search details are invalid. Check the name and year and try again.",
        response.status,
        detail
      );
    }

    if (response.status === 400) {
      throw new ApiError(
        detail || "Please enter a valid movie, actor, or director name.",
        response.status,
        detail
      );
    }

    throw new ApiError(
      "The recommendation service returned an unexpected error. Please try again.",
      response.status,
      detail
    );
  }

  if (!payload || !Array.isArray(payload.recommendations)) {
    throw new ApiError(
      "The recommendation service returned an unexpected response.",
      response.status
    );
  }

  return payload;
}
