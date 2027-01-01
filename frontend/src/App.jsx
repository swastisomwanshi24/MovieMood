import { useEffect, useRef } from "react";
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import HowItWorks from "./components/HowItWorks";
import RecommendationResults from "./components/RecommendationResults";
import Footer from "./components/Footer";
import { ErrorState, LoadingState } from "./components/StateViews";
import useRecommendations from "./hooks/useRecommendations";

export default function App() {
  const { search, result, error, isLoading } = useRecommendations();
  const resultsRef = useRef(null);
  const showResults = isLoading || Boolean(error) || Boolean(result);

  useEffect(() => {
    if ((result || error) && resultsRef.current) {
      resultsRef.current.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }
  }, [result, error]);

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-ink-950">
      <Navbar />

      <main>
        <Hero onSearch={search} isLoading={isLoading} />

        {showResults ? (
          <section
            id="results"
            ref={resultsRef}
            className="relative scroll-mt-20 border-b border-white/5 bg-ink-950"
          >
            <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
              {isLoading ? <LoadingState /> : null}
              {!isLoading && error ? <ErrorState error={error} /> : null}
              {!isLoading && !error && result ? (
                <RecommendationResults
                  result={result}
                  onSearchAlternative={(name, searchType) =>
                    search(name, "", searchType)
                  }
                />
              ) : null}
            </div>
          </section>
        ) : null}

        <HowItWorks />
      </main>

      <Footer />
    </div>
  );
}
