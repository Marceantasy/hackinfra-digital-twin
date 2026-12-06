// Panel de isócronas (F1): desde qué base se llega a qué parte del barrio, con el tráfico de ahora, y cuánto
// agranda esa área la prioridad semafórica.
import { COVERAGE_BASES } from '../data/useCoverage.js';
import { COVER_BANDS, coverCss } from '../map/colors.js';
import Segmented from './Segmented.jsx';

const minLabel = (s) => (s % 60 ? `${(s / 60).toFixed(1).replace('.', ',')} min` : `${s / 60} min`);
const pct = (x) => (Number.isFinite(x) ? `${Math.round(x)} %` : '—');

export default function Coverage({ coverage }) {
  const c = coverage;
  const ths = c.thresholds;
  const sum = c.data?.summary;
  // misma clave que el backend (f"{th/60:g}"): 2.5 min → pct_len_2.5min
  const key = (th) => `pct_len_${Number((th / 60).toFixed(4))}min`;
  return (
    <section className="block" aria-labelledby="cover-h">
      <h2 id="cover-h" className="label">Cobertura desde una base</h2>
      {!c.live ? (
        <p className="cover__hint">Disponible con la simulación en tiempo real.</p>
      ) : (
        <>
          <p className="cover__hint">
            Hasta dónde llega una emergencia en pocos minutos con el tráfico de ahora (se actualiza cada 5 s).
          </p>
          <div className="cover__bases" role="group" aria-label="Origen de la cobertura">
            {COVERAGE_BASES.map((b) => (
              <button key={b.id} type="button" className="btn" aria-pressed={c.origin?.id === b.id}
                title={b.label} onClick={() => (c.origin?.id === b.id ? c.off() : c.choose(b))}>
                {b.short}
              </button>
            ))}
            <button type="button" className="btn" aria-pressed={c.picking || c.origin?.id === 'clic'}
              onClick={c.picking ? c.off : c.startPicking}>
              {c.picking ? 'Clic en el mapa…' : 'Otro punto'}
            </button>
          </div>
          {c.active && (
            <>
              <Segmented label="Tiempos que pinta el mapa" wide value={c.prio ? 'prio' : 'base'}
                onChange={(v) => c.setPrio(v === 'prio')}
                options={[{ value: 'base', label: 'Sin prioridad' }, { value: 'prio', label: 'Con prioridad' }]} />
              <div className="cover__legend" aria-label="Leyenda de tiempos de llegada">
                {ths.slice(0, COVER_BANDS.length).map((th, i) => (
                  <span key={th}><i style={{ background: coverCss(i) }} />≤ {minLabel(th)}</span>
                ))}
                <span><i style={{ background: coverCss(-1) }} />más</span>
              </div>
              {sum ? (
                <table className="cover__table">
                  <thead>
                    <tr><th scope="col">Red alcanzada en</th><th scope="col">Sin prioridad</th><th scope="col">Con prioridad</th></tr>
                  </thead>
                  <tbody>
                    {ths.map((th) => (
                      <tr key={th}>
                        <th scope="row">{minLabel(th)}</th>
                        <td className="num">{pct(sum.base?.[key(th)])}</td>
                        <td className="num cover__prio">{pct(sum.prioridad?.[key(th)])}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                !c.error && <p className="cover__hint">Calculando…</p>
              )}
              <button type="button" className="btn btn--block" onClick={c.off}>Quitar cobertura</button>
            </>
          )}
          {c.error && <p className="cover__error" role="alert">{c.error}</p>}
        </>
      )}
    </section>
  );
}
