// Panel del turno de llamadas SAMU (F2). Cada llamada es una ambulancia que sale del Hospital de Carabineros (el único
// hospital del área, research/bases-emergencia.md), va al lugar de la llamada, atiende y vuelve al hospital con el
// paciente. Ida y vuelta van con baliza y cada tramo se compara con la misma ambulancia sin prioridad (decisión 0025).
import { useState } from 'react';
import Segmented from './Segmented.jsx';
import { mmss } from './format.js';
import { nodeLabel } from '../data/network.js';

const RATES = [6, 12, 24];
const pct = (x) => (Number.isFinite(x) ? `${Math.round(x)} %` : '—');
const time = (x) => (Number.isFinite(x) ? mmss(x) : '—');

export const PHASE = {
  ida: { label: 'Ida', tone: 'sodio' },
  en_lugar: { label: 'Atendiendo', tone: 'freno' },
  vuelta: { label: 'Vuelta', tone: 'sodio' },
  en_hospital: { label: 'En el hospital', tone: 'paso' },
  interrumpida: { label: 'Interrumpida', tone: 'neutro' },
  sin_ruta: { label: 'Sin ruta', tone: 'neutro' },
};

function legs(r) {
  if (r.phase === 'en_hospital')
    return `${time(r.total_s)} llamada → hospital · sin prioridad ${time(r.base_total_s)}`;
  if (Number.isFinite(r.ida_s)) return `ida ${time(r.ida_s)} · sin prioridad ${time(r.base_ida_s)}`;
  return 'midiendo la ida…';
}

export default function Shift({ shift, network }) {
  const [rate, setRate] = useState(12);
  // El turno usa el mejor método (decisión 0023). El agente queda fuera: con la caché vacía cada medición tarda y
  // frenaría el reloj de la demo.
  const strategy = 'vaciado_adaptativo';
  const st = shift.stats;
  const running = Boolean(st?.running);
  const thrMin = st ? Math.round(st.threshold_s / 60) : 4;
  const scene = st?.on_scene_s ? Math.round(st.on_scene_s / 60) : 1;
  const hospital = st?.hospital?.label || 'Hospital de Carabineros';
  return (
    <section className="block" aria-labelledby="shift-h">
      <h2 id="shift-h" className="label">
        Turno SAMU{running && <span className="num"> · {st.n_called} llamadas</span>}
      </h2>
      {!shift.live ? (
        <p className="shift__hint">Disponible con la simulación en tiempo real.</p>
      ) : (
        <>
          <p className="shift__hint">
            Llamadas que aparecen solas. Cada ambulancia sale del <b>{hospital}</b> (el único hospital del área), va al
            lugar de la llamada, atiende {scene} min y <b>vuelve al hospital con el paciente</b>. Ida y vuelta van con baliza y
            verde anticipado; cada tramo se compara con la misma ambulancia sin prioridad.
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
                  <dt>Llamada → hospital, con prioridad</dt>
                  <dd className="num">{time(st.chosen.mean_total_s)}</dd>
                </div>
                <div>
                  <dt>Sin prioridad</dt>
                  <dd className="num">{time(st.base.mean_total_s)}</dd>
                </div>
                <div>
                  <dt>Ida en ≤ {thrMin} min, con prioridad</dt>
                  <dd className="num">{pct(st.chosen.pct_under)}</dd>
                </div>
                <div>
                  <dt>Sin prioridad</dt>
                  <dd className="num">{pct(st.base.pct_under)}</dd>
                </div>
              </dl>
              <p className="shift__meta num">
                {st.n_arrived} de {st.n_called} ya llegaron al hospital{st.failed ? ` · ${st.failed} sin ruta` : ''}
              </p>
              <ol className="shift__list">
                {st.recent.slice(0, 5).map((r) => {
                  const ph = PHASE[r.phase] || PHASE.ida;
                  const place = nodeLabel(network?.nodeById?.get(String(r.dest_node)), r.dest_node);
                  return (
                    <li key={`${st.shift_id}:${r.n}`} className="shift__item">
                      <div className="shift__row">
                        <span className="shift__name">Llamada {r.n} · {place}</span>
                        <span className={`pill pill--${ph.tone}`}>{ph.label}</span>
                      </div>
                      <span className="shift__legs num">{legs(r)}</span>
                    </li>
                  );
                })}
              </ol>
            </>
          )}
        </>
      )}
    </section>
  );
}
