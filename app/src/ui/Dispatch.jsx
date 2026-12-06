import Segmented from './Segmented.jsx';
import { STRATEGIES, VEHICLES } from '../data/useTrip.js';
import { nodeLabel } from '../data/network.js';

const HELP = {
  base: 'La emergencia espera en los rojos y en las filas como cualquier auto: el escenario actual.',
  prioridad: 'Cada semáforo de la ruta le da verde anticipado al acercarse y luego vuelve a su ciclo.',
  ruteo: 'Elige la ruta con A* según las colas del momento, en vez del camino más corto.',
  ruteo_prioridad: 'Combina las dos: ruta con A* según las colas del momento y prioridad semafórica en cada cruce (decisión 0015).',
  ola_verde: 'Desfases coordinados a lo largo del corredor (Fase 4).',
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
  const { vehicleType, strategy, origin, dest, picking, status } = trip;
  const loading = status === 'loading';
  const vehicle = VEHICLES.find((v) => v.value === vehicleType)?.label.toLowerCase();

  return (
    <section className="block block--dispatch" aria-labelledby="dispatch-h">
      <h2 id="dispatch-h" className="label">
        Despacho de emergencia
      </h2>

      <Segmented label="Tipo de vehículo" value={vehicleType} onChange={trip.setVehicleType} options={VEHICLES} wide />

      <div className="field">
        <span className="field__label">Estrategia</span>
        <Segmented
          label="Estrategia"
          value={strategy}
          onChange={trip.setStrategy}
          wide
          options={STRATEGIES.map((s) => ({
            value: s.value,
            label: s.short,
            disabled: s.disabled,
            title: s.disabled ? 'Llega en la Fase 4' : s.label,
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
          Sin conexión con la API: la ruta y la demora se estiman en el navegador sobre la red real (sin el
          motor ni el efecto en el resto del tráfico). Levanta la API y la página se reconecta sola.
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
              {loading ? 'Midiendo el viaje…' : `Despachar ${vehicle}`}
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
