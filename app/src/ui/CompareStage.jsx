import { useLayoutEffect, useMemo, useRef, useState } from 'react';
import MapView, { fitView } from '../map/MapView.jsx';
import { ALL_STRATEGIES } from '../data/useTrip.js';
import { mmss } from './format.js';

// Vista comparativa: el mapa se divide en dos con la misma vista (moverse en uno mueve el otro).
// Izquierda: la emergencia sin prioridad (base). Derecha: la estrategia elegida. Las dos parten en el mismo
// instante sobre el mismo tráfico, así se ve cuál llega antes y por dónde.

function boundsOf(points) {
  let [w, s, e, n] = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, y] of points) {
    w = Math.min(w, x);
    e = Math.max(e, x);
    s = Math.min(s, y);
    n = Math.max(n, y);
  }
  return Number.isFinite(w) ? [[w, s], [e, n]] : null;
}

function PaneHead({ side, label, progress, result }) {
  const enRuta = progress.phase === 'en-ruta';
  return (
    <header className={`pane__head pane__head--${side}`}>
      <span className="pane__label">
        <span className="pane__side">{side === 'base' ? 'Escenario actual' : 'Propuesta'}</span>
        {label}
      </span>
      <span className={`pane__chip${enRuta ? ' pane__chip--sirena' : ' pane__chip--llego'}`} role="status">
        {enRuta ? (
          <>
            En camino · <span className="num">{mmss(progress.elapsed)}</span>
          </>
        ) : (
          <>
            Llegó · <span className="num">{mmss(result?.t_real_s)}</span>
          </>
        )}
      </span>
    </header>
  );
}

export default function CompareStage({ sim, trip, progress, baseProgress, fleet = null }) {
  const ref = useRef(null);
  const [viewState, setViewState] = useState(null);
  const { result, baseResult } = trip;

  // Al abrir la comparación se encuadran las dos rutas (y A/B) en cada mitad.
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || !baseResult || !result) return;
    const pts = [
      ...(baseResult.route_coords || []),
      ...(result.route_coords || []),
      ...[trip.origin?.position, trip.dest?.position].filter(Boolean),
    ];
    const b = boundsOf(pts) || sim.network?.bounds;
    if (!b) return;
    const narrow = window.innerWidth <= 900; // como theme.css: en pantallas angostas, una mitad arriba y otra abajo
    const size = narrow
      ? { width: el.clientWidth, height: el.clientHeight / 2 }
      : { width: el.clientWidth / 2, height: el.clientHeight };
    setViewState(fitView(b, size));
    // Solo al empezar una comparación nueva, no en cada frame.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [baseResult]);

  const baseTrip = useMemo(() => ({ ...trip, result: baseResult, picking: null }), [trip, baseResult]);
  const chosenTrip = useMemo(() => ({ ...trip, picking: null }), [trip]);
  const label = (s) => ALL_STRATEGIES.find((x) => x.value === s)?.label ?? s;
  // La emergencia elegida va inyectada en la simulación en vivo: en la mitad base no se dibuja.
  const hideChosen = useMemo(() => (result?.vehicle_id ? [result.vehicle_id] : null), [result]);

  const common = {
    network: sim.network,
    signals: sim.signals,
    frame: sim.frame,
    animate: sim.playing,
    fleet,
    viewState,
    onViewStateChange: setViewState,
  };

  return (
    <div className="compare" ref={ref}>
      <section className="pane" aria-label="Escenario actual: sin prioridad">
        {viewState && (
          <MapView
            {...common}
            trip={baseTrip}
            ghost={baseProgress.ghost}
            arrived={baseProgress.phase !== 'en-ruta'}
            hideVehicleIds={hideChosen}
            noPreempt
          />
        )}
        <PaneHead side="base" label={label('base')} progress={baseProgress} result={baseResult} />
      </section>
      <section className="pane" aria-label={`Propuesta: ${label(result?.strategy)}`}>
        {viewState && (
          <MapView {...common} trip={chosenTrip} ghost={progress.ghost} arrived={progress.phase !== 'en-ruta'} />
        )}
        <PaneHead side="propuesta" label={label(result?.strategy)} progress={progress} result={result} />
      </section>
    </div>
  );
}
