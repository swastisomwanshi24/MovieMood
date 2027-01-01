import { AlertIcon } from "./Icons";

export function LoadingState() {
  return (
    <div role="status" aria-live="polite">
      <span className="sr-only">
        Finding five movies that match your mood...
      </span>

      <div className="flex items-center gap-3 text-[11px] font-extrabold uppercase tracking-[0.2em] text-cream-400">
        <span
          className="h-4 w-4 animate-spin rounded-full border-2 border-gold-400/25 border-t-gold-400"
          aria-hidden="true"
        />
        Reading the mood...
      </div>

      <div className="mt-6 h-72 animate-pulse rounded-[2rem] border border-white/10 bg-white/[0.03] sm:h-80" />

      <div className="mt-5 grid gap-5 sm:grid-cols-2">
        {[0, 1, 2, 3].map((item) => (
          <div
            key={item}
            className="h-80 animate-pulse rounded-3xl border border-white/10 bg-white/[0.03]"
            style={{ animationDelay: `${item * 120}ms` }}
          />
        ))}
      </div>
    </div>
  );
}

function errorHeading(error) {
  if (error?.status === 404) {
    return "We couldn't find that one.";
  }
  if (error?.status === 409) {
    return "That title is a double feature.";
  }
  if (error?.status === 0) {
    return "The projector went dark.";
  }
  if (error?.status === 400) {
    return "Give us a name to work with.";
  }
  return "Something interrupted the search.";
}

export function ErrorState({ error }) {
  return (
    <div
      className="overflow-hidden rounded-[2rem] border border-red-400/20 bg-gradient-to-br from-red-950/30 via-ink-900/80 to-ink-950 p-7 sm:p-10"
      role="alert"
    >
      <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-red-300/25 bg-red-400/10 text-red-200">
          <AlertIcon className="h-6 w-6" />
        </span>

        <div className="max-w-2xl">
          <p className="text-[10px] font-extrabold uppercase tracking-[0.22em] text-red-300/85">
            Search failed
          </p>
          <h2 className="mt-2 font-display text-4xl leading-none tracking-wide text-cream-50 sm:text-5xl">
            {errorHeading(error)}
          </h2>
          <p className="mt-4 text-sm leading-6 text-cream-300 sm:text-base">
            {error?.message ||
              "Something went wrong while fetching recommendations."}
          </p>

          <a
            href="#discover"
            className="mt-6 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.04] px-4 py-2 text-[10px] font-extrabold uppercase tracking-[0.16em] text-cream-200 transition hover:border-gold-400/35 hover:text-gold-200"
          >
            Try another search
          </a>
        </div>
      </div>
    </div>
  );
}
