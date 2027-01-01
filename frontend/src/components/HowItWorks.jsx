import { FilmIcon, SearchIcon, SparkIcon } from "./Icons";

const STEPS = [
  {
    number: "01",
    title: "Pick a film or name",
    description:
      "Type a movie title, actor or director. Casing and extra spaces are handled for you, and you can add a release year to disambiguate movie titles.",
    icon: SearchIcon,
  },
  {
    number: "02",
    title: "We read its mood",
    description:
      "MovieMood compares genres, keywords, overview, top cast and director using weighted TF-IDF features and cosine similarity.",
    icon: FilmIcon,
  },
  {
    number: "03",
    title: "Meet five matches",
    description:
      "The closest films are ranked by their similarity score, so every recommendation shares the content signature of your starting film.",
    icon: SparkIcon,
  },
];

export default function HowItWorks() {
  return (
    <section
      id="how-it-works"
      className="relative mx-auto max-w-6xl scroll-mt-24 px-5 py-20 sm:px-8 sm:py-28"
    >
      <div className="max-w-2xl">
        <p className="text-[11px] font-extrabold uppercase tracking-[0.24em] text-gold-400">
          How MovieMood works
        </p>
        <h2 className="mt-3 font-display text-5xl leading-[0.92] tracking-wide text-cream-50 sm:text-6xl">
          One title in.{" "}
          <span className="text-gold-300">Five moods out.</span>
        </h2>
        <p className="mt-4 text-base leading-7 text-cream-400">
          No ratings to game and no endless scrolling. MovieMood looks at what a
          film is made of and finds its closest neighbours in the TMDB 5,000
          collection.
        </p>
      </div>

      <div className="mt-12 grid gap-5 md:grid-cols-3">
        {STEPS.map(({ number, title, description, icon: Icon }) => (
          <article
            key={number}
            className="group relative overflow-hidden rounded-3xl border border-white/10 bg-ink-900/70 p-6 transition duration-300 hover:-translate-y-1 hover:border-gold-400/30 hover:bg-ink-850 sm:p-7"
          >
            <div className="flex items-center justify-between">
              <span className="font-display text-5xl leading-none text-gold-400/35 transition duration-300 group-hover:text-gold-400/60">
                {number}
              </span>
              <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-white/[0.03] text-gold-300 transition duration-300 group-hover:border-gold-400/30 group-hover:bg-gold-400/10">
                <Icon className="h-5 w-5" />
              </span>
            </div>

            <h3 className="mt-8 font-display text-3xl tracking-wide text-cream-50">
              {title}
            </h3>
            <p className="mt-3 text-sm leading-6 text-cream-400">
              {description}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}
