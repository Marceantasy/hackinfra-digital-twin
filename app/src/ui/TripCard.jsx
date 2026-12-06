import { ALL_STRATEGIES, VEHICLES } from '../data/useTrip.js';
import { edgeLabel, nodeLabel } from '../data/network.js';
import { int, mmss, vehHours } from './format.js';

// Barra de demora: el tramo "libre" en tiza y el exceso como taco rayado en rojo freno.
function DelayBar({ free, real }) {
  const ratio = real > 0 ? Math.min(1, free / real) : 1;
  return (
    <div className="delaybar" aria-hidden="true">
      <span className="delaybar__free" style={{ width: `${ratio * 100}%` }} />
      <span className="delaybar__jam" style={{ width: `${(1 - ratio) * 100}%` }} />
    </div>
  );
}

export default function TripCard({ trip, network }) {
  const { status, result } = trip;
  if (status === 'loading' && !result) {
    return (
      <section className="tripcard tripcard--loading" aria-live="polite">
        <p className="label">Midiendo el viaje con el tráfico de este instante…</p>
        <div className="delaybar delaybar--skeleton" />
      </section>
    );
  }
  if (!result) return null;

  const vehicle = VEHICLES.find((v) => v.value === result.vehicle_type)?.label ?? result.vehicle_type;
  const strategy = ALL_STRATEGIES.find((s) => s.value === result.strategy)?.label ?? result.strategy;
  const slowest = network?.byId.get(String(result.slowest_edge));
  const waits = [...(result.waits || [])].filter((w) => w.wait_s > 0).sort((a, b) => b.wait_s - a.wait_s);
  const totalWait = waits.reduce((s, w) => s + w.wait_s, 0);
  const delay = result.delay_s ?? result.t_real_s - result.t_free_s;
  const bg = result.background;

  return (
    <section className={`tripcard${status === 'loading' ? ' tripcard--stale' : ''}`} aria-live="polite" aria-label="Resultado del viaje">
      <header className="tripcard__head">
        <p className="eyebrow">
          {vehicle} · {strategy}
          {result.estimate && <span className="tag">estimación sin conexión</span>}
        </p>
        <button type="button" className="icon-btn" onClick={trip.clear} aria-label="Cerrar resultado">
          <svg viewBox="0 0 16 16" aria-hidden="true">
            <path d="M4 4l8 8M12 4l-8 8" />
          </svg>
        </button>
      </header>

      <div className="tripcard__hero">
        <p className={`tripcard__delay num${delay <= 0 ? ' is-clear' : ''}`}>
          {delay > 0 ? '+' : ''}
          {mmss(delay)}
        </p>
        <p className="tripcard__delay-label">
          de demora
          <br />
          por el tráfico
        </p>
      </div>

      <DelayBar free={result.t_free_s} real={result.t_real_s} />
      <div className="tripcard__times num">
        <span>
          <i className="dot dot--free" /> Con calle libre {mmss(result.t_free_s)}
        </span>
        <span>
          Con tráfico {mmss(result.t_real_s)} <i className="dot dot--jam" />
        </span>
      </div>

      <dl className="stats stats--3">
        <div>
          <dt>Detenciones</dt>
          <dd className="num">{int(result.stops)}</dd>
        </div>
        <div>
          <dt>En rojos y filas</dt>
          <dd className="num">{mmss(totalWait)}</dd>
        </div>
        <div>
          <dt>Semáforos a favor</dt>
          <dd className="num">{int(result.preempted_signals?.length ?? 0)}</dd>
        </div>
      </dl>

      <div className="tripcard__section">
        <p className="label">Tramo más lento</p>
        <p className="tripcard__strong">{edgeLabel(slowest ?? { id: result.slowest_edge })}</p>
      </div>

      {waits.length > 0 && (
        <div className="tripcard__section">
          <p className="label">Dónde esperó</p>
          <ol className="waits">
            {waits.slice(0, 3).map((w) => (
              <li key={w.node_id}>
                <span>{nodeLabel(network?.nodeById.get(String(w.node_id)), w.node_id)}</span>
                <span className="num">{Math.round(w.wait_s)} s</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {bg && (
        <div className="tripcard__section tripcard__bg">
          <p className="label">Resto del tráfico · próximos 15 min</p>
          <dl className="stats stats--3">
            <div>
              <dt>Viajes completados</dt>
              <dd className="num">{int(bg.trips_completed)}</dd>
            </div>
            <div>
              <dt>Pendientes</dt>
              <dd className="num">{int(bg.trips_pending)}</dd>
            </div>
            <div>
              <dt>Demora total</dt>
              <dd className="num">
                {vehHours(bg.total_delay_s)}
                <span className="unit">veh·h</span>
              </dd>
            </div>
          </dl>
        </div>
      )}
    </section>
  );
}
