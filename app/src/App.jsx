import { useState } from 'react';
import MapView from './map/MapView.jsx';
import Rail from './ui/Rail.jsx';
import { useSimulation } from './data/useSimulation.js';
import { useTrip } from './data/useTrip.js';
import TripCard from './ui/TripCard.jsx';
import { useTripProgress } from './data/useTripProgress.js';
import { VEHICLES } from './data/useTrip.js';
import { mmss } from './ui/format.js';

export default function App() {
  const sim = useSimulation();
  const trip = useTrip({ mode: sim.mode, network: sim.network, signals: sim.signals, frame: sim.frame });
  const [highlightId, setHighlightId] = useState(null);
  const progress = useTripProgress(trip.result, sim.frame, { playing: sim.playing, speed: sim.speed });
  const r = trip.result;
  const vehicleLabel = r && (VEHICLES.find((v) => v.value === r.vehicle_type)?.label ?? r.vehicle_type);

  return (
    <div className="shell">
      <main className="stage" aria-label="Mapa de la red">
        <MapView network={sim.network} signals={sim.signals} frame={sim.frame} highlightId={highlightId} trip={trip} ghost={progress.ghost} arrived={progress.phase !== "en-ruta"} animate={sim.playing} />
        {trip.picking && (
          <p className="stage__hint" role="status">
            {trip.picking === 'origin' ? 'Clic en el mapa para elegir el origen (A)' : 'Ahora el destino (B)'}
          </p>
        )}
        {trip.status === 'loading' && (
          <p className="stage__hint" role="status">Despachando…</p>
        )}
        {progress.phase === 'en-ruta' && trip.status !== 'loading' && (
          <p className="stage__hint stage__hint--sirena" role="status">
            {vehicleLabel} en camino · <span className="num">{mmss(progress.elapsed)}</span>
          </p>
        )}
        {progress.phase === 'llego' && trip.status !== 'loading' && <TripCard trip={trip} network={sim.network} />}
        {!sim.network && !sim.error && <p className="stage__loading">Cargando la red…</p>}
      </main>
      <Rail sim={sim} trip={trip} onHighlight={setHighlightId} />
    </div>
  );
}
