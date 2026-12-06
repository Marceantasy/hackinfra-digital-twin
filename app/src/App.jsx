import { useState } from 'react';
import MapView from './map/MapView.jsx';
import Rail from './ui/Rail.jsx';
import { useSimulation } from './data/useSimulation.js';

export default function App() {
  const sim = useSimulation();
  const [highlightId, setHighlightId] = useState(null);

  return (
    <div className="shell">
      <main className="stage" aria-label="Mapa de la red">
        <MapView network={sim.network} frame={sim.frame} highlightId={highlightId} />
        {!sim.network && !sim.error && <p className="stage__loading">Cargando la red…</p>}
      </main>
      <Rail sim={sim} onHighlight={setHighlightId} />
    </div>
  );
}
