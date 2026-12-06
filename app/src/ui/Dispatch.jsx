import Segmented from './Segmented.jsx';
import { STRATEGIES } from '../data/useTrip.js';
import { nodeLabel } from '../data/network.js';

const HELP = {
  vaciado_adaptativo: 'Toma la ruta más corta y adelanta el verde en los semáforos del camino justo cuando hace falta (según la fila y la hora de llegada), para que cada fila se vacíe antes de que llegue la emergencia. Es el método que mejor rindió en las tres demandas.',
  anticipada_ruteo: 'Elige la ruta más rápida con el tráfico de ahora y adelanta el verde en los semáforos del camino, para que cada fila se vacíe justo antes de que llegue la emergencia.',
  agente_ruteo: 'Igual que el verde anticipado, pero un agente de IA (Velum Labs) decide en qué cruces adelantar el verde. En las pruebas rinde igual que la regla; si el agente no responde, se aplica la regla.',
};

function Stop({ letter, label, node, active }) {
  return (
    <li className={`stop${active ? ' stop--active' : ''}${node ? ' stop--set' : ''}`}>
      <span className={`stop__pin stop__pin--${letter}`} aria-hidden="true">
        {letter}
      </span>
      <span className="stop__text">
        <span className="stop__label">{label}</span>
        <span className="stop__value">
          {node ? nodeLabel(node) : active ? 'Haz clic en el mapa…' : 'Sin elegir'}
        </span>
      </span>
    </li>
  );
}

export default function Dispatch({ trip, ready, offline }) {
  // Sin selector de vehículo: ambulancia y bomberos se mueven igual en el motor, así que el despacho manual siempre
  // es una ambulancia. Los escenarios con un clic pueden seguir usando bomberos (useTrip.launch).
  const { strategy, origin, dest, picking, status } = trip;
  const loading = status === 'loading';

  return (
    <section className="block block--dispatch" aria-labelledby="dispatch-h">
      <h2 id="dispatch-h" className="label">
        Despacho de emergencia
      </h2>
      <p className="hint">
        Elige el origen y el destino en el mapa y despacha: verás dos mapas con la misma ambulancia sobre el mismo
        tráfico, uno con el escenario actual (la ruta de un GPS con tráfico, sin prioridad semafórica) y otro con la
        propuesta.
      </p>

      <div className="field">
        <span className="field__label">Propuesta</span>
        <Segmented
          label="Propuesta"
          value={strategy}
          onChange={trip.setStrategy}
          wide
          options={STRATEGIES.map((s) => ({
            value: s.value,
            label: s.short,
            title: s.label,
          }))}
        />
        <p className="hint">{HELP[strategy]}</p>
      </div>

      <ol className="stops">
        <Stop letter="A" label="Origen" node={origin} active={picking === 'origin'} />
        <Stop letter="B" label="Destino" node={dest} active={picking === 'dest'} />
      </ol>

      {offline && (
        <p className="hint" role="note">
          Sin conexión con el servidor: la ruta y la demora se estiman en el navegador sobre las calles reales, sin
          medir el efecto en el resto del tráfico. La página se reconecta sola cuando el servidor vuelve.
        </p>
      )}
      {trip.error && (
        <p className="alert alert--inline" role="alert">
          {trip.error}
        </p>
      )}

      <div className="row">
        {origin && dest && !picking ? (
          <>
            <button type="button" className="btn btn--primary" onClick={trip.dispatch} disabled={loading}>
              {loading ? 'Midiendo el viaje…' : 'Despachar emergencia'}
            </button>
            <button type="button" className="btn" onClick={trip.startPicking} disabled={loading}>
              Otro viaje
            </button>
          </>
        ) : picking ? (
          <button type="button" className="btn btn--block" onClick={trip.clear}>
            Cancelar
          </button>
        ) : (
          <button type="button" className="btn btn--block btn--accent-outline" onClick={trip.startPicking} disabled={!ready}>
            Elegir origen y destino en el mapa
          </button>
        )}
      </div>
    </section>
  );
}
