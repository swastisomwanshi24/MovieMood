import { HERO_POSTER_COLUMNS } from "../data/heroPosters";
import { buildPosterUrl } from "../utils/poster";

function PosterSequence({ posters }) {
  return (
    <div className="poster-sequence">
      {posters.map((posterPath) => {
        const url = buildPosterUrl(posterPath);
        if (!url) {
          return null;
        }
        return (
          <div key={posterPath} className="poster-tile">
            <img
              src={url}
              alt=""
              loading="lazy"
              decoding="async"
              fetchPriority="low"
              draggable="false"
            />
          </div>
        );
      })}
    </div>
  );
}

export default function HeroPosterWall() {
  return (
    <div
      aria-hidden="true"
      className="hero-poster-wall pointer-events-none absolute inset-y-0 right-0 z-[1] w-[82%] select-none overflow-hidden sm:w-[74%] lg:w-[64%] xl:w-[60%]"
    >
      <div className="hero-poster-columns absolute inset-0 flex justify-end gap-2 px-3 opacity-70 sm:gap-3 sm:px-4 sm:opacity-75 lg:gap-3.5 lg:px-0 lg:opacity-80">
        {HERO_POSTER_COLUMNS.map((column, index) => (
          <div
            key={index}
            className={`hero-poster-column relative h-full flex-1 overflow-hidden ${
              index >= 4
                ? "hidden lg:block"
                : index >= 3
                  ? "hidden sm:block"
                  : ""
            }`}
          >
            <div
              className={`poster-track ${
                column.direction === "down"
                  ? "poster-track--down"
                  : "poster-track--up"
              }`}
              style={{
                "--poster-duration": `${column.duration}s`,
                marginTop: `${column.offset}px`,
              }}
            >
              <PosterSequence posters={column.posters} />
              <PosterSequence posters={column.posters} />
            </div>
          </div>
        ))}
      </div>

      <div className="hero-poster-fade absolute inset-0" />
    </div>
  );
}
