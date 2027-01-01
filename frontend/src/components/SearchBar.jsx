import { useRef, useState } from "react";
import { ArrowRightIcon, SearchIcon } from "./Icons";

const SUGGESTIONS = [
  "Toy Story",
  "The Dark Knight",
  "Alien",
  "Pulp Fiction",
  "Tom Hanks",
  "Christopher Nolan",
];

const PLACEHOLDER_PHRASES = [
  "Search a movie...",
  "Search an actor...",
  "Search a director...",
];

function Spinner() {
  return (
    <span
      className="h-4 w-4 animate-spin rounded-full border-2 border-ink-950/30 border-t-ink-950"
      aria-hidden="true"
    />
  );
}

export default function SearchBar({ onSearch, isLoading }) {
  const [title, setTitle] = useState("");
  const [year, setYear] = useState("");
  const [formError, setFormError] = useState("");
  const inputRef = useRef(null);

  const submitSearch = (nextTitle, nextYear) => {
    if (isLoading) {
      return;
    }

    const cleanTitle = nextTitle.trim();
    const cleanYear = nextYear.trim();

    if (!cleanTitle) {
      setFormError("Enter a movie, actor or director to search.");
      inputRef.current?.focus();
      return;
    }

    if (cleanYear && !/^\d{4}$/.test(cleanYear)) {
      setFormError("Release year must be 4 digits, for example 1995.");
      return;
    }

    setFormError("");
    onSearch(cleanTitle, cleanYear);
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    submitSearch(title, year);
  };

  const handleSuggestion = (suggestion) => {
    if (isLoading) {
      return;
    }
    setTitle(suggestion);
    setYear("");
    setFormError("");
    onSearch(suggestion, "");
  };

  return (
    <form onSubmit={handleSubmit} className="mt-8" noValidate>
      <div className="rounded-[1.75rem] border border-white/10 bg-ink-900/75 p-2 shadow-2xl shadow-black/40 backdrop-blur-xl transition duration-300 focus-within:border-gold-400/40">
        <div className="flex flex-col gap-2 sm:flex-row">
          <label className="relative flex min-w-0 flex-1 items-center">
            <span className="sr-only">Movie title, actor, or director</span>
            <SearchIcon className="pointer-events-none absolute left-4 h-5 w-5 text-cream-500" />
            <input
              ref={inputRef}
              type="text"
              value={title}
              onChange={(event) => {
                setTitle(event.target.value);
                if (formError) {
                  setFormError("");
                }
              }}
              autoComplete="off"
              spellCheck="false"
              className="h-14 w-full rounded-2xl border border-transparent bg-white/[0.035] pl-12 pr-4 text-base font-medium text-cream-50 outline-none transition focus:border-gold-400/25 focus:bg-white/[0.055]"
            />
            {title ? null : (
              <span
                aria-hidden="true"
                className="search-placeholder pointer-events-none absolute inset-y-0 left-12 right-4 flex items-center overflow-hidden text-base font-medium text-cream-500"
              >
                <span className="search-placeholder-animated relative block h-6 w-full">
                  {PLACEHOLDER_PHRASES.map((phrase, index) => (
                    <span
                      key={phrase}
                      className="search-placeholder-phrase absolute inset-0 flex items-center whitespace-nowrap"
                      style={{ animationDelay: `${index * 2.4}s` }}
                    >
                      {phrase}
                    </span>
                  ))}
                </span>
                <span className="search-placeholder-static whitespace-nowrap">
                  Movie, actor or director...
                </span>
              </span>
            )}
          </label>

          <label className="relative flex items-center sm:w-32">
            <span className="sr-only">
              Release year for movie searches (optional)
            </span>
            <input
              type="text"
              inputMode="numeric"
              value={year}
              onChange={(event) => {
                setYear(event.target.value.replace(/\D/g, "").slice(0, 4));
                if (formError) {
                  setFormError("");
                }
              }}
              maxLength={4}
              placeholder="Year (opt.)"
              title="Optional: add a release year for movie searches (disambiguates duplicate titles)"
              className="h-14 w-full rounded-2xl border border-transparent bg-white/[0.035] px-4 text-center text-sm font-medium tracking-[0.12em] text-cream-100 outline-none transition placeholder:tracking-normal placeholder:text-cream-500 focus:border-gold-400/25 focus:bg-white/[0.055] sm:text-left"
            />
          </label>

          <button
            type="submit"
            disabled={isLoading}
            className="inline-flex h-14 shrink-0 cursor-pointer items-center justify-center gap-2 rounded-2xl bg-gold-400 px-6 text-xs font-extrabold uppercase tracking-[0.14em] text-ink-950 transition duration-200 hover:bg-gold-300 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-65"
          >
            {isLoading ? (
              <>
                <Spinner />
                Searching
              </>
            ) : (
              <>
                Recommend
                <ArrowRightIcon className="h-4 w-4" />
              </>
            )}
          </button>
        </div>
      </div>

      {formError ? (
        <p className="mt-2.5 pl-2 text-sm font-medium text-red-300" role="alert">
          {formError}
        </p>
      ) : null}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <span className="mr-1 text-[10px] font-extrabold uppercase tracking-[0.2em] text-cream-500">
          Try a classic
        </span>
        {SUGGESTIONS.map((suggestion) => (
          <button
            key={suggestion}
            type="button"
            onClick={() => handleSuggestion(suggestion)}
            disabled={isLoading}
            className="cursor-pointer rounded-full border border-white/10 bg-white/[0.025] px-3 py-1.5 text-xs font-semibold text-cream-300 transition hover:border-gold-400/35 hover:bg-gold-400/10 hover:text-gold-200 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {suggestion}
          </button>
        ))}
      </div>
    </form>
  );
}
