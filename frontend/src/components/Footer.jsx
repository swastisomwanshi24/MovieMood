import { FilmIcon } from "./Icons";

export default function Footer() {
  return (
    <footer className="border-t border-white/5 bg-ink-950">
      <div className="mx-auto flex max-w-6xl items-center px-5 py-8 sm:px-8">
        <div className="inline-flex items-center gap-2.5">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg border border-gold-400/30 bg-gold-400/10 text-gold-300">
            <FilmIcon className="h-4 w-4" />
          </span>
          <span className="font-display text-xl tracking-[0.14em] text-cream-100">
            Movie<span className="text-gold-400">Mood</span>
          </span>
        </div>
      </div>
    </footer>
  );
}
