// Panel del turno de llamadas SAMU (F2). Las llamadas salen solas desde las bases reales (research/bases-emergencia.md)
// y se miden con la estrategia elegida y sin prioridad, sobre el mismo estado del tráfico.
import { useState } from 'react';
import Segmented from './Segmented.jsx';
import { mmss } from './format.js';

const RATES = [6, 12, 24];
const pct = (x) => (Number.isFinite(x) ? `${Math.round(x)} %` : '—');
const secs = (x) => (Number.isFinite(x) ? `${Math.round(x)} s` : '—');

export default function Shift({ shift }) {
  const [rate, setRate] = useState(12);
  // El turno usa el mejor método (decisión 0023). El agente queda fuera: con la caché vacía cada medición tarda y
  // frenaría el reloj de la demo.
  const strategy = 'anticipada_ruteo';
  const st = shift.stats;
  const running = Boolean(st?.running);
  const thrMin = st ? Math.round(st.threshold_s / 60) : 4;
  return (
    <section className="block" aria-labelledby="shift-h">
      <h2 id="shift-h" className="label">
        Turno SAMU{running && <span className="num"> · {st.n_called} llamadas</span>}
      </h2>
      {!shift.live ? (
        <p className="shift__hint">Requiere la API en vivo.</p>
      ) : (
        <>
          <p className="shift__hint">
            Emergencias que aparecen solas desde las bases reales. Cada llamada se mide con el mejor método (ruteo + verde anticipado) y sin prioridad: la demora
            que le pone el tráfico y si llega en ≤ {thrMin} min (el tramo urbano de la meta de 8 min del SAMU).
          </p>
          <Segmented label="Llamadas por hora" value={rate} disabled={running} onChange={setRate}
            options={RATES.map((r) => ({ value: r, label: `${r}/h` }))} />
          <button type="button" className={`btn btn--block${running ? '' : ' btn--primary'}`}
            onClick={() => (running ? shift.stop() : shift.start({ rate_per_h: rate, strategy }))}>
            {running ? 'Detener turno' : 'Iniciar turno'}
          </button>
          {shift.error && <p className="shift__error" role="alert">{shift.error}</p>}
          {st && st.n_measured > 0 && (
            <>
              <dl className="stats">
                <div>
                  <dt>Demora media con prioridad</dt>
                  <dd className="num">{secs(st.chosen.mean_delay_s)}</dd>
                </div>
                <div>
                  <dt>Sin prioridad</dt>
                  <dd className="num">{secs(st.base.mean_delay_s)}</dd>
                </div>
                <div>
                  <dt>≤ {thrMin} min con prioridad</dt>
                  <dd className="num">{pct(st.chosen.pct_under)}</dd>
                </div>
                <div>
                  <dt>≤ {thrMin} min sin prioridad</dt>
                  <dd className="num">{pct(st.base.pct_under)}</dd>
                </div>
              </dl>
              <p className="shift__meta num">{st.n_arrived} de {st.n_measured} llegaron{st.failed ? ` · ${st.failed} sin ruta` : ''}</p>
              <ol className="shift__list">
                {st.recent.slice(0, 5).map((r) => (
                  <li key={`${r.vehicle_id}@${r.t_call}`} className={r.arrived ? '' : 'shift__item--enruta'}>
                    <span>{r.vehicle_type === 'bomberos' ? 'Bom' : 'Amb'} · {r.origin}</span>
                    <span className="num">{mmss(r.travel_s)} <small>(sin prioridad {mmss(r.base_travel_s)})</small></span>
                  </li>
                ))}
              </ol>
            </>
          )}
        </>
      )}
    </section>
  );
}
