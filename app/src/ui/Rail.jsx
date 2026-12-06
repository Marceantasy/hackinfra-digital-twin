import { useMemo, useState } from 'react';
import { OCC_GRADIENT, SATURATED, occCss } from '../map/colors.js';
import { CONTROL_ICONS } from '../map/icons.js';
import { edgeLabel } from '../data/network.js';
import Segmented from './Segmented.jsx';
import Dispatch from './Dispatch.jsx';
import Fleet from './Fleet.jsx';
import Coverage from './Coverage.jsx';
import Shift from './Shift.jsx';
import { CaseButtons } from './Cases.jsx';

// 0,25× y 0,5×: cámara lenta para ver el efecto de despachar una emergencia.
const SPEEDS = [0.25, 0.5, 1, 5, 20];
const speedLabel = (s) => `${String(s).replace('.', ',')}×`;

function clock(t = 0) {
  const s = Math.max(0, Math.floor(t));
  const hh = String(Math.floor(s / 3600)).padStart(2, '0');
  const mm = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${hh}:${mm}:${ss}`;
}

function SourceBadge({ mode, link }) {
  let tone = 'sodio';
  let text = 'Conectando…';
  if (mode === 'mock') text = 'Sin conexión · simulación grabada';
  if (mode === 'live') {
    if (link === 'open') [tone, text] = ['paso', 'Simulación en tiempo real'];
    else if (link === 'retrying') [tone, text] = ['freno', 'Reconectando…'];
    else if (link === 'error') [tone, text] = ['freno', 'Sin conexión'];
    else text = 'Conectando…';
  }
  return (
    <span className={`badge badge--${tone}`} role="status">
      <i aria-hidden="true" />
      {text}
    </span>
  );
}

// Franja de pista: el elemento firma. Asfalto, línea central segmentada y relleno por ocupación.
function Lane({ value, color }) {
  return (
    <span className="lane" aria-hidden="true">
      <span className="lane__fill" style={{ transform: `scaleX(${Math.max(0.02, value)})`, background: color }} />
    </span>
  );
}

function Pulse({ history }) {
  const points = useMemo(() => {
    if (history.length < 2) return '';
    const max = Math.max(1, ...history.map((h) => h.queue));
    return history
      .map((h, i) => `${((i / (history.length - 1)) * 100).toFixed(2)},${(30 - (h.queue / max) * 28).toFixed(2)}`)
      .join(' ');
  }, [history]);
  return (
    <svg className="pulse" viewBox="0 0 100 32" preserveAspectRatio="none" aria-hidden="true">
      <line x1="0" y1="31" x2="100" y2="31" className="pulse__base" />
      {points && <polyline points={points} className="pulse__line" vectorEffect="non-scaling-stroke" />}
    </svg>
  );
}

export default function Rail({ sim, trip, fleet = null, cases = null, shift = null, coverage = null, onHighlight }) {
  const { mode, link, error, network, frame, history, playing, speed, params } = sim;
  // Limpiar: cancela el caso en curso, vacía viaje y flota y, en vivo, reinicia el motor con los mismos parámetros.
  const clearAll = () => {
    cases?.dismiss();
    trip.reset();
    if (mode === 'live') sim.restart({});
  };
  const [demand, setDemand] = useState(null); // valor del slider mientras se arrastra
  const live = mode === 'live';
  const demandPct = demand ?? Math.round((params.demand_mult ?? 1) * 100);

  const metrics = useMemo(() => {
    if (!frame) return null;
    let queue = 0;
    let saturated = 0;
    for (const e of frame.edges) {
      queue += e.queue || 0;
      if ((e.occupancy || 0) >= SATURATED) saturated++;
    }
    return {
      queue,
      saturatedPct: frame.edges.length ? Math.round((saturated / frame.edges.length) * 100) : 0,
      vehicles: frame.vehicles?.length ?? 0,
    };
  }, [frame]);

  const top = useMemo(() => {
    if (!frame || !network) return [];
    return [...frame.edges]
      .filter((e) => (e.occupancy || 0) > 0)
      .sort((a, b) => b.occupancy - a.occupancy || b.queue - a.queue)
      .slice(0, 4)
      .map((e) => ({ ...e, edge: network.byId.get(String(e.edge_id)) }));
  }, [frame, network]);

  return (
    <aside className="rail" aria-label="Panel de control">
      <header className="rail__head">
        <p className="eyebrow">Prioridad para emergencias · Gemelo digital de Santiago</p>
        <div className="rail__title">
          <h1>ClearCancha</h1>
          <SourceBadge mode={mode} link={link} />
        </div>
        <p className="rail__intro">
          Tráfico simulado de Ñuñoa sobre sus calles y semáforos reales. El color de cada calle muestra qué tan llena
          está y cada semáforo muestra su luz del momento.
        </p>
      </header>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <Dispatch trip={trip} ready={Boolean(network)} offline={mode === 'mock'} />

      <Fleet fleet={fleet} />
      {shift && <Shift shift={shift} network={network} />}
      {coverage && <Coverage coverage={coverage} />}

      {cases && <CaseButtons cases={cases} live={mode === 'live'} />}

      <section className="block block--hero" aria-label="Estado de la red">
        <div className="hero">
          <div>
            <p className="label">Vehículos en fila</p>
            <p className="hero__value num">
              {metrics ? metrics.queue.toLocaleString('es-CL') : '—'}
              <span className="unit">veh</span>
            </p>
          </div>
          <div className="hero__clock">
            <p className="label">Tiempo simulado</p>
            <p className="num clock">{clock(frame?.t)}</p>
          </div>
        </div>
        <Pulse history={history} />
        <dl className="stats">
          <div>
            <dt>Calles saturadas</dt>
            <dd className="num">{metrics ? `${metrics.saturatedPct} %` : '—'}</dd>
          </div>
          <div>
            <dt>Vehículos circulando</dt>
            <dd className="num">{metrics ? metrics.vehicles.toLocaleString('es-CL') : '—'}</dd>
          </div>
        </dl>
      </section>

      <section className="block" aria-labelledby="sim-h">
        <h2 id="sim-h" className="label">
          Simulación
        </h2>
        <div className="row row--stack">
          <button
            type="button"
            className="btn btn--primary"
            onClick={() => sim.setPlaying(!playing)}
            disabled={!frame}
            aria-label={playing ? 'Pausar' : 'Reproducir'}
          >
            {playing ? (
              <svg viewBox="0 0 16 16" aria-hidden="true">
                <rect x="3.5" y="2.5" width="3" height="11" rx="1" />
                <rect x="9.5" y="2.5" width="3" height="11" rx="1" />
              </svg>
            ) : (
              <svg viewBox="0 0 16 16" aria-hidden="true">
                <path d="M5 2.8v10.4a.6.6 0 0 0 .9.5l8.2-5.2a.6.6 0 0 0 0-1L5.9 2.3a.6.6 0 0 0-.9.5z" />
              </svg>
            )}
            {playing ? 'Pausar' : 'Reproducir'}
          </button>
          <Segmented
            label="Velocidad"
            wide
            value={speed}
            disabled={!frame}
            onChange={sim.setSpeed}
            options={SPEEDS.map((s) => ({ value: s, label: speedLabel(s) }))}
          />
        </div>

        <div className="field">
          <div className="field__head">
            <label htmlFor="demanda">Demanda de tráfico</label>
            <output htmlFor="demanda" className="num">
              {demandPct} %
            </output>
          </div>
          <input
            id="demanda"
            type="range"
            min={50}
            max={150}
            step={10}
            value={demandPct}
            disabled={!live}
            onChange={(e) => setDemand(Number(e.target.value))}
            onPointerUp={() => demand != null && (sim.restart({ demand_mult: demand / 100 }), setDemand(null))}
            onKeyUp={() => demand != null && (sim.restart({ demand_mult: demand / 100 }), setDemand(null))}
          />
        </div>

        <div className="field">
          <span className="field__label">Periodo</span>
          <Segmented
            label="Periodo"
            value={params.period}
            disabled={!live}
            onChange={(p) => sim.restart({ period: p })}
            options={[
              { value: 'punta', label: 'Hora punta' },
              { value: 'valle', label: 'Fuera de punta' },
            ]}
          />
        </div>
        <button
          type="button"
          className="btn btn--block"
          onClick={clearAll}
          disabled={trip.status === 'loading' || Boolean(cases?.running)}
          aria-label="Reiniciar simulación: quita las emergencias y los casos en curso"
        >
          Reiniciar simulación
        </button>
        {!live && mode !== 'probing' && (
          <p className="hint">Sin conexión con el servidor: se reproduce una simulación grabada. La demanda y el periodo se cambian con la simulación en tiempo real.</p>
        )}
      </section>

      <section className="block block--grow" aria-labelledby="top-h">
        <h2 id="top-h" className="label">
          Calles más cargadas
        </h2>
        {!frame ? (
          <p className="hint">Cargando el tráfico…</p>
        ) : top.length === 0 ? (
          <p className="hint">Sin filas: el tráfico fluye libre.</p>
        ) : (
          <ol className="top">
            {top.map((e) => (
              <li key={e.edge_id}>
                <button
                  type="button"
                  onMouseEnter={() => onHighlight(String(e.edge_id))}
                  onMouseLeave={() => onHighlight(null)}
                  onFocus={() => onHighlight(String(e.edge_id))}
                  onBlur={() => onHighlight(null)}
                >
                  <span className="top__name">{edgeLabel(e.edge ?? { id: e.edge_id })}</span>
                  <span className="top__val num">
                    <span className="top__meta">{e.queue} veh</span>
                    {Math.round(e.occupancy * 100)} %
                  </span>
                  <Lane value={e.occupancy} color={occCss(e.occupancy)} />
                </button>
              </li>
            ))}
          </ol>
        )}
      </section>

      <footer className="block legend" aria-label="Leyenda">
        <p className="label">Ocupación de la calle</p>
        <span className="lane lane--legend" style={{ '--ramp': OCC_GRADIENT }} aria-hidden="true" />
        <div className="legend__ticks num" aria-hidden="true">
          <span style={{ left: '0%' }}>0 %</span>
          <span style={{ left: '40%' }}>40 %</span>
          <span style={{ left: '80%' }}>80 %</span>
        </div>
        {network && (
          <ul className="controls">
            <li>
              <img src={CONTROL_ICONS.signal.url} alt="" width="7" height="14" />
              <span className="num">{network.stats.signals}</span> semáforos
            </li>
            <li>
              <img src={CONTROL_ICONS.stop.url} alt="" width="12" height="12" />
              <span className="num">{network.stats.stops}</span> Pare
            </li>
            <li>
              <img src={CONTROL_ICONS.give_way.url} alt="" width="12" height="11" />
              <span className="num">{network.stats.giveWays}</span> Ceda el paso
            </li>
          </ul>
        )}
      </footer>
    </aside>
  );
}
