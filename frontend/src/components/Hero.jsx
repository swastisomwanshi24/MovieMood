import HeroPosterWall from "./HeroPosterWall";
import SearchBar from "./SearchBar";

export default function Hero({ onSearch, isLoading }) {
  return (
    <section
      id="top"
      className="hero-glow relative isolate overflow-hidden border-b border-white/5"
    >
      <div className="hero-grid pointer-events-none absolute inset-0" />

      <HeroPosterWall />
      <div
        className="hero-readability-fade pointer-events-none absolute inset-0 z-[2]"
        aria-hidden="true"
      />

      <div className="relative mx-auto grid max-w-6xl gap-12 px-5 pb-16 pt-12 sm:px-8 sm:pb-24 sm:pt-16 lg:grid-cols-[1.08fr_0.92fr] lg:items-center lg:gap-10">
        <div className="relative z-10">
          <p className="animate-rise flex items-center gap-3 text-[11px] font-extrabold uppercase tracking-[0.24em] text-gold-300">
            <span className="h-px w-8 bg-gold-400/70" aria-hidden="true" />
            Movies that feel like the ones you love
          </p>

          <h1
            className="animate-rise text-shadow-glow mt-6 font-display text-[clamp(4.25rem,10vw,7.5rem)] leading-[0.86] tracking-[0.015em] text-cream-50"
            style={{ animationDelay: "80ms" }}
          >
            Find your next
            <span className="block text-gold-400">obsession.</span>
          </h1>

          <p
            className="animate-rise mt-6 max-w-xl text-base leading-7 text-cream-300 sm:text-lg sm:leading-8"
            style={{ animationDelay: "160ms" }}
          >
            One film you already love is all it takes. MovieMood reads its
            genres, themes, cast and director, then finds five films that share
            the same DNA.
          </p>

          <div id="discover" className="scroll-mt-24">
            <SearchBar onSearch={onSearch} isLoading={isLoading} />
          </div>
        </div>

        <div className="hidden lg:block" aria-hidden="true" />
      </div>
    </section>
  );
}
