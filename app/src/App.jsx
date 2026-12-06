import { useState } from 'react';
import MapView from './map/MapView.jsx';
import Rail from './ui/Rail.jsx';
import { useSimulation } from './data/useSimulation.js';
import { useTrip } from './data/useTrip.js';
import TripCard from './ui/TripCard.jsx';

export default function App() {
  const sim = useSimulation();
  const trip = useTrip({ mode: sim.mode, network: sim.network });
  const [highlightId, setHighlightId] = useState(null);

  return (
    <div className="shell">
      <main className="stage" aria-label="Mapa de la red">
        <MapView network={sim.network} frame={sim.frame} highlightId={highlightId} trip={trip} />
        {trip.picking && (
          <p className="stage__hint" role="status">
            {trip.picking === 'origin' ? 'Clic en el mapa para elegir el origen (A)' : 'Ahora el destino (B)'}
          </p>
        )}
        <TripCard trip={trip} network={sim.network} />
        {!sim.network && !sim.error && <p className="stage__loading">Cargando la red…</p>}
      </main>
      <Rail sim={sim} trip={trip} onHighlight={setHighlightId} />
    </div>
  );
}
