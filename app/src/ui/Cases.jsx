import { SCENARIOS } from '../data/scenarios.js';

// Casos borde con un clic (C2): botones en el riel y un aviso en el mapa con la historia del caso, que sirve
// de guion para el pitch.

export function CaseButtons({ cases, live }) {
  return (
    <section className="block" aria-labelledby="cases-h">
      <h2 id="cases-h" className="label">
        Casos borde · un clic
      </h2>
      <div className="cases">
        {SCENARIOS.map((sc) => (
          <button
            key={sc.id}
            type="button"
            className={`case${cases.active?.id === sc.id ? ' case--active' : ''}`}
            onClick={() => cases.run(sc)}
            disabled={!live || cases.running}
            title={sc.story}
          >
            <span className="case__title">{sc.title}</span>
            <span className="case__where">{sc.where}</span>
          </button>
        ))}
      </div>
      {!live && <p className="hint">Requiere la API en vivo: las emergencias se inyectan en el motor.</p>}
    </section>
  );
}

export function CaseBanner({ cases }) {
  const sc = cases.active;
  if (!sc) return null;
  return (
    <aside className="case-banner" role="status" aria-live="polite">
      <div>
        <p className="eyebrow">
          Caso borde · {sc.where}
          {cases.running && <span className="tag">despachando…</span>}
        </p>
        <p className="case-banner__title">{sc.title}</p>
        <p className="case-banner__story">{sc.story}</p>
      </div>
      <button type="button" className="icon-btn" onClick={cases.dismiss} aria-label="Cerrar caso">
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <path d="M4 4l8 8M12 4l-8 8" />
        </svg>
      </button>
    </aside>
  );
}
