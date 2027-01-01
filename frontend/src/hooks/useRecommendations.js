import { useCallback, useEffect, useRef, useState } from "react";
import { getRecommendations } from "../api/recommendations";

export default function useRecommendations() {
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const activeRequest = useRef(null);

  const search = useCallback(async (query, year = "", searchType = "auto") => {
    const cleanQuery = query.trim();

    if (!cleanQuery) {
      setResult(null);
      setError({
        message: "Enter a movie, actor, or director to get started.",
        status: 400,
      });
      return;
    }

    if (activeRequest.current) {
      activeRequest.current.abort();
    }

    const controller = new AbortController();
    activeRequest.current = controller;

    setIsLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await getRecommendations(cleanQuery, {
        year: String(year).trim(),
        searchType,
        signal: controller.signal,
      });

      if (activeRequest.current === controller) {
        setResult(data);
      }
    } catch (requestError) {
      if (requestError?.name === "AbortError") {
        return;
      }

      if (activeRequest.current === controller) {
        setError({
          message:
            requestError?.message ||
            "Something went wrong while finding recommendations. Please try again.",
          status: requestError?.status ?? 0,
        });
      }
    } finally {
      if (activeRequest.current === controller) {
        setIsLoading(false);
        activeRequest.current = null;
      }
    }
  }, []);

  useEffect(() => {
    return () => {
      activeRequest.current?.abort();
    };
  }, []);

  return { search, result, error, isLoading };
}
