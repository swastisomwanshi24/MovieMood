import { FilmIcon } from "./Icons";

export default function Navbar() {
  return (
    <header className="sticky top-0 z-50 border-b border-white/5 bg-ink-950/80 backdrop-blur-xl">
      <nav
        className="mx-auto flex h-20 max-w-6xl items-center justify-between px-5 sm:px-8"
        aria-label="Main navigation"
      >
        <a href="#top" className="group inline-flex items-center gap-3">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-gold-400/35 bg-gold-400/10 text-gold-300 transition duration-300 group-hover:bg-gold-400/20">
            <FilmIcon className="h-5 w-5" />
          </span>
          <span className="font-display text-2xl tracking-[0.14em] text-cream-50">
            Movie<span className="text-gold-400">Mood</span>
          </span>
        </a>

        <div className="hidden items-center gap-8 sm:flex">
          <a
            href="#discover"
            className="text-sm font-medium text-cream-300 transition hover:text-gold-300"
          >
            Discover
          </a>
          <a
            href="#how-it-works"
            className="text-sm font-medium text-cream-300 transition hover:text-gold-300"
          >
            How it works
          </a>
        </div>

        <a
          href="#discover"
          className="rounded-full border border-gold-400/25 bg-gold-400/10 px-4 py-2 text-[10px] font-extrabold uppercase tracking-[0.18em] text-gold-200 transition hover:bg-gold-400/20 sm:hidden"
        >
          Search
        </a>
      </nav>
    </header>
  );
}
