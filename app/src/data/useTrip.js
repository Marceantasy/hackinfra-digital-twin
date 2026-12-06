// Despacho de una emergencia: tipo, estrategia, origen y destino con clics y POST /trip (contrato 0006).
// En modo mock responde con data/mock/trip_results.json.
import { useCallback, useState } from 'react';
import mockTrips from '../../../data/mock/trip_results.json';
import { API_URL } from './useSimulation.js';
import { nearestNode, snapToStreet, routeCoords } from './network.js';

export const VEHICLES = [
  { value: 'ambulancia', label: 'Ambulancia' },
  { value: 'bomberos', label: 'Bomberos' },
];

// ola_verde se habilita cuando el motor la implemente (Fase 4); hoy la API responde 501.
export const STRATEGIES = [
  { value: 'base', label: 'Sin prioridad', short: 'Base' },
  { value: 'prioridad', label: 'Prioridad semafórica', short: 'Prioridad' },
  { value: 'ruteo', label: 'Ruteo inteligente', short: 'Ruteo' },
  { value: 'ruteo_prioridad', label: 'Ruteo + prioridad', short: 'Ruteo+P' },
  { value: 'ola_verde', label: 'Ola verde', short: 'Ola verde', disabled: true },
];

async function postTrip(body) {
  const res = await fetch(`${API_URL}/trip`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : `la API respondió ${res.status}`;
    throw new Error(res.status === 501 ? `Esa estrategia todavía no está implementada en el motor (${detail}).` : detail);
  }
  return data;
}

function mockTrip({ vehicle_type, strategy }) {
  const r =
    mockTrips.find((t) => t.strategy === strategy && t.vehicle_type === vehicle_type) ||
    mockTrips.find((t) => t.vehicle_type === vehicle_type) ||
    mockTrips[0];
  return new Promise((ok) => setTimeout(() => ok({ ...r, strategy, vehicle_type, mock: true }), 450));
}

export function useTrip({ mode, network }) {
  const [vehicleType, setVehicleType] = useState('ambulancia');
  const [strategy, setStrategy] = useState('base');
  const [origin, setOrigin] = useState(null); // nodo de la red
  const [dest, setDest] = useState(null);
  const [picking, setPicking] = useState(null); // 'origin' | 'dest' | null
  const [status, setStatus] = useState('idle'); // idle | loading | done | error
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const startPicking = useCallback(() => {
    setOrigin(null);
    setDest(null);
    setResult(null);
    setError(null);
    setStatus('idle');
    setPicking('origin');
  }, []);

  const clear = useCallback(() => {
    setOrigin(null);
    setDest(null);
    setResult(null);
    setError(null);
    setStatus('idle');
    setPicking(null);
  }, []);

  // Clic en el mapa: el marcador queda donde se hizo clic (sobre la calle); el viaje usa el cruce más cercano.
  const pickAt = useCallback(
    (lonLat) => {
      if (!picking || !network) return;
      const onStreet = snapToStreet(network, lonLat) || lonLat;
      const near = nearestNode(network, onStreet);
      if (!near) return;
      const node = { ...near, position: onStreet, node_position: near.position };
      if (picking === 'origin') {
        setOrigin(node);
        setPicking('dest');
      } else {
        if (origin && node.id === origin.id) {
          setError('El destino tiene que ser un cruce distinto del origen.');
          return;
        }
        setDest(node);
        setPicking(null);
        setError(null);
      }
    },
    [picking, network, origin],
  );

  const dispatch = useCallback(async () => {
    if (!origin || !dest || !network) return;
    setStatus('loading');
    setError(null);
    const body = {
      vehicle_type: vehicleType,
      strategy,
      origin: [origin.position[1], origin.position[0]], // [lat, lon]
      dest: [dest.position[1], dest.position[0]],
    };
    try {
      const r = mode === 'live' ? await postTrip(body) : await mockTrip(body);
      const coords = r.route_coords?.length ? r.route_coords : routeCoords(network, r.route);
      setResult({ ...r, route_coords: coords });
      setStatus('done');
    } catch (err) {
      setError(err.message || 'No se pudo medir el viaje.');
      setStatus('error');
    }
  }, [origin, dest, network, vehicleType, strategy, mode]);

  return {
    vehicleType,
    setVehicleType,
    strategy,
    setStrategy,
    origin,
    dest,
    picking,
    status,
    result,
    error,
    startPicking,
    pickAt,
    dispatch,
    clear,
  };
}
