import { ALL_STRATEGIES, VEHICLES } from '../data/useTrip.js';
import { edgeLabel } from '../data/network.js';
import { int, mmss, vehHours } from './format.js';

// Resumen de la vista comparativa: el mismo viaje de emergencia sin prioridad (base) y con la estrategia
// elegida, sobre el mismo tráfico. Muestra cuánto gana la emergencia y cuánto le cuesta al resto (Hito C).

const totalWait = (r) => (r.waits || []).reduce((s, w) => s + Math.max(0, w.wait_s), 0);
const delayOf = (r) => r.delay_s ?? r.t_real_s - r.t_free_s;

// better: 'lower' si menos es mejor, 'higher' si más es mejor. fmt formatea el valor; dfmt, la diferencia.
const ROWS = [
  { key: 't_real', label: 'Tiempo de viaje', get: (r) => r.t_real_s, fmt: mmss, dfmt: mmss, better: 'lower' },
  { key: 'delay', label: 'Demora por el tráfico', get: delayOf, fmt: mmss, dfmt: mmss, better: 'lower' },
  { key: 't_free', label: 'Con la calle libre', get: (r) => r.t_free_s, fmt: mmss, dfmt: mmss, better: null },
  { key: 'stops', label: 'Detenciones', get: (r) => r.stops, fmt: int, dfmt: int, better: 'lower' },
  { key: 'wait', label: 'En rojos y filas', get: totalWait, fmt: mmss, dfmt: mmss, better: 'lower' },
  { key: 'pre', label: 'Semáforos a favor', get: (r) => r.preempted_signals?.length ?? 0, fmt: int, dfmt: int, better: 'higher' },
];

const BG_ROWS = [
  { key: 'done', label: 'Viajes completados', get: (b) => b.trips_completed, fmt: int, dfmt: int, better: 'higher' },
  { key: 'pend', label: 'Viajes pendientes', get: (b) => b.trips_pending, fmt: int, dfmt: int, better: 'lower' },
  {
    key: 'bgdelay',
    label: 'Demora total',
    get: (b) => b.total_delay_s,
    fmt: (s) => `${vehHours(s)} veh·h`,
    dfmt: (s) => `${vehHours(s)} veh·h`,
    better: 'lower',
  },
];

function Delta({ a, b, dfmt, better }) {
  if (!Number.isFinite(a) || !Number.isFinite(b)) return <td className="cmp__delta">—</td>;
  const d = b - a;
  if (Math.abs(d) < 0.5) return <td className="cmp__delta is-same">igual</td>;
  const good = better === 'lower' ? d < 0 : better === 'higher' ? d > 0 : null;
  const tone = good == null ? '' : good ? ' is-good' : ' is-bad';
  return (
    <td className={`cmp__delta num${tone}`}>
      {d > 0 ? '+' : '−'}
      {dfmt(Math.abs(d))}
    </td>
  );
}

function Row({ row, base, chosen }) {
  const a = row.get(base);
  const b = row.get(chosen);
  return (
    <tr>
      <th scope="row">{row.label}</th>
      <td className="num">{row.fmt(a)}</td>
      <td className="num">{row.fmt(b)}</td>
      <Delta a={a} b={b} dfmt={row.dfmt} better={row.better} />
    </tr>
  );
}

// Dos barras con la misma escala: el tiempo libre en tiza y la demora rayada en rojo.
function RaceBar({ label, r, max, tone }) {
  const free = (r.t_free_s / max) * 100;
  const jam = (Math.max(0, r.t_real_s - r.t_free_s) / max) * 100;
  return (
    <div className="race">
      <span className={`race__label race__label--${tone}`}>{label}</span>
      <div className="race__track" aria-hidden="true">
        <span className="delaybar__free" style={{ width: `${free}%` }} />
        <span className="delaybar__jam" style={{ width: `${jam}%` }} />
      </div>
      <span className="race__val num">{mmss(r.t_real_s)}</span>
    </div>
  );
}

export default function CompareCard({ trip, network }) {
  const { result: chosen, baseResult: base } = trip;
  if (!chosen || !base) return null;

  const vehicle = VEHICLES.find((v) => v.value === chosen.vehicle_type)?.label ?? chosen.vehicle_type;
  const strat = ALL_STRATEGIES.find((s) => s.value === chosen.strategy);
  const gain = base.t_real_s - chosen.t_real_s;
  const pct = base.t_real_s > 0 ? Math.round((Math.abs(gain) / base.t_real_s) * 100) : 0;
  const max = Math.max(base.t_real_s, chosen.t_real_s, 1);
  const slow = (r) => edgeLabel(network?.byId.get(String(r.slowest_edge)) ?? { id: r.slowest_edge });
  const sameRoute = (base.route || []).join() === (chosen.route || []).join();
  const hasBg = base.background && chosen.background;
  const estimate = base.estimate || chosen.estimate;

  return (
    <section className="tripcard cmpcard" aria-live="polite" aria-label="Comparación de estrategias">
      <header className="tripcard__head">
        <p className="eyebrow">
          {vehicle} · Escenario actual vs. {strat?.label ?? chosen.strategy}
          {estimate && <span className="tag">estimación sin conexión</span>}
        </p>
        <button type="button" className="icon-btn" onClick={trip.clear} aria-label="Cerrar comparación">
          <svg viewBox="0 0 16 16" aria-hidden="true">
            <path d="M4 4l8 8M12 4l-8 8" />
          </svg>
        </button>
      </header>

      <div className="tripcard__hero">
        <p className={`tripcard__delay num${gain >= 0 ? ' is-clear' : ''}`}>
          {gain >= 0 ? '−' : '+'}
          {mmss(Math.abs(gain))}
        </p>
        <p className="tripcard__delay-label">
          {Math.abs(gain) < 1 ? (
            <>
              llega al mismo
              <br />
              tiempo que sin prioridad
            </>
          ) : (
            <>
              {gain > 0 ? 'llega antes' : 'llega después'} que sin prioridad
              <br />
              <span className="num">{pct} %</span> {gain > 0 ? 'más rápido' : 'más lento'}
            </>
          )}
        </p>
      </div>

      <div className="races">
        <RaceBar label="Actual" r={base} max={max} tone="base" />
        <RaceBar label={strat?.short ?? chosen.strategy} r={chosen} max={max} tone="propuesta" />
      </div>

      <table className="cmp">
        <thead>
          <tr>
            <th scope="col">Emergencia</th>
            <th scope="col">Actual</th>
            <th scope="col">{strat?.short ?? chosen.strategy}</th>
            <th scope="col">Diferencia</th>
          </tr>
        </thead>
        <tbody>
          {ROWS.map((row) => (
            <Row key={row.key} row={row} base={base} chosen={chosen} />
          ))}
          <tr>
            <th scope="row">Tramo más lento</th>
            <td className="cmp__text">{slow(base)}</td>
            <td className="cmp__text">{slow(chosen)}</td>
            <td className="cmp__delta is-same">{sameRoute ? 'misma ruta' : 'otra ruta'}</td>
          </tr>
        </tbody>
        {hasBg && (
          <tbody className="cmp__bg">
            <tr>
              <th scope="colgroup" colSpan={4}>
                Resto del tráfico · próximos 15 min
              </th>
            </tr>
            {BG_ROWS.map((row) => (
              <Row key={row.key} row={row} base={base.background} chosen={chosen.background} />
            ))}
          </tbody>
        )}
      </table>
      {!hasBg && (
        <p className="hint">Sin conexión con el servidor no se mide el efecto en el resto del tráfico.</p>
      )}
    </section>
  );
}
