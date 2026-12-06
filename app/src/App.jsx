import { useState } from 'react';
import MapView from './map/MapView.jsx';
import Rail from './ui/Rail.jsx';
import { useSimulation } from './data/useSimulation.js';
import { useTrip } from './data/useTrip.js';
import TripCard from './ui/TripCard.jsx';
import CompareStage from './ui/CompareStage.jsx';
import CompareCard from './ui/CompareCard.jsx';
import { useTripProgress } from './data/useTripProgress.js';
import { useFleet } from './data/useFleet.js';
import { useScenarios } from './data/scenarios.js';
import { CaseBanner } from './ui/Cases.jsx';
import { VEHICLES } from './data/useTrip.js';
import { mmss } from './ui/format.js';
import { useCoverage } from './data/useCoverage.js';
import { useShift } from './data/useShift.js';

export default function App() {
  const sim = useSimulation();
  const trip = useTrip({ mode: sim.mode, network: sim.network, signals: sim.signals, frame: sim.frame });
  const [highlightId, setHighlightId] = useState(null);
  const clock = { playing: sim.playing, speed: sim.speed };
  const progress = useTripProgress(trip.result, sim.frame, clock);
  // Vista comparativa: la misma emergencia sin prioridad (base), lado a lado con la estrategia elegida.
  const baseProgress = useTripProgress(trip.baseResult, sim.frame, clock);
  const r = trip.result;
  const vehicleLabel = r && (VEHICLES.find((v) => v.value === r.vehicle_type)?.label ?? r.vehicle_type);
  const compare = Boolean(r && trip.baseResult);
  // Varias emergencias en la red (C1): estado de cada una en el frame actual.
  const fleet = useFleet(trip, sim.frame, sim.network);
  // Casos de ejemplo con un clic (C2).
  const cases = useScenarios(sim, trip);
  const loading = trip.status === 'loading';
  // Turno de llamadas SAMU (F2).
  const shift = useShift(sim.mode);
  // Isócronas de cobertura (F1).
  const coverage = useCoverage(sim.mode);

  return (
    <div className="shell">
      <main className="stage" aria-label="Mapa de la red">
        {compare ? (
          <CompareStage sim={sim} trip={trip} progress={progress} baseProgress={baseProgress} fleet={fleet} />
        ) : (
          <MapView fleet={fleet} network={sim.network} signals={sim.signals} frame={sim.frame} highlightId={highlightId} trip={trip} ghost={progress.ghost} arrived={progress.phase !== 'en-ruta'} animate={sim.playing} coverage={coverage} shiftMarks={shift.marks} />
        )}
        {trip.picking && (
          <p className="stage__hint" role="status">
            {trip.picking === 'origin' ? 'Haz clic en el mapa para elegir el origen (A)' : 'Ahora haz clic en el destino (B)'}
          </p>
        )}
        {loading && (
          <p className="stage__hint" role="status">
            {trip.comparing ? 'Midiendo el escenario actual y la propuesta…' : 'Despachando…'}
          </p>
        )}
        {!compare && progress.phase === 'en-ruta' && !loading && (
          <p className="stage__hint stage__hint--sirena" role="status">
            {vehicleLabel} en camino · <span className="num">{mmss(progress.elapsed)}</span>
          </p>
        )}
        {!compare && progress.phase === 'llego' && !loading && <TripCard trip={trip} network={sim.network} />}
        {compare && progress.phase === 'llego' && baseProgress.phase === 'llego' && !loading && (
          <CompareCard trip={trip} network={sim.network} />
        )}
        <CaseBanner cases={cases} />
        {!sim.network && !sim.error && <p className="stage__loading">Cargando la red…</p>}
      </main>
      <Rail sim={sim} trip={trip} fleet={fleet} cases={cases} shift={shift} coverage={compare ? null : coverage} onHighlight={setHighlightId} />
    </div>
  );
}
