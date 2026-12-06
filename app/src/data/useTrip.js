// Despacho de una emergencia: tipo, estrategia, origen y destino con clics y POST /trip (contrato 0006).
// Sin API (respaldo) estima el viaje en el navegador sobre la red real del recorte (offlineTrip.js).
import { useCallback, useRef, useState } from 'react';
import { API_URL } from './useSimulation.js';
import { nearestNode, snapToStreet, routeCoords } from './network.js';
import { measuredTimeline, offlineTrip } from './offlineTrip.js';
import { fleetEntry } from './fleet.js';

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

export function useTrip({ mode, network, signals, frame }) {
  const frameRef = useRef(frame); // el frame del instante del despacho, sin recrear el callback en cada tick
  frameRef.current = frame;
  const [vehicleType, setVehicleType] = useState('ambulancia');
  const [strategy, setStrategy] = useState('base');
  const [origin, setOrigin] = useState(null); // nodo de la red
  const [dest, setDest] = useState(null);
  const [picking, setPicking] = useState(null); // 'origin' | 'dest' | null
  const [status, setStatus] = useState('idle'); // idle | loading | done | error
  const [result, setResult] = useState(null);
  // Vista comparativa: con una estrategia distinta de la base también se mide el mismo viaje sin prioridad.
  const [baseResult, setBaseResult] = useState(null);
  const [comparing, setComparing] = useState(false); // si el despacho en curso mide también la base
  const [error, setError] = useState(null);
  // Emergencias despachadas en vivo (C1). Los contadores dan "Ambulancia 1, 2…" y el color de cada una.
  const [fleet, setFleet] = useState([]);
  const fleetCount = useRef({});
  const fleetIndex = useRef(0);
  // Quita de la flota las que ya no están (fleetState decide cuándo); sin re-render si no cambia nada.
  const pruneFleet = useCallback((keepIds) => {
    setFleet((f) => (f.every((e) => keepIds.has(e.id)) ? f : f.filter((e) => keepIds.has(e.id))));
  }, []);

  const startPicking = useCallback(() => {
    setOrigin(null);
    setDest(null);
    setResult(null);
    setBaseResult(null);
    setError(null);
    setStatus('idle');
    setPicking('origin');
  }, []);

  const clear = useCallback(() => {
    setOrigin(null);
    setDest(null);
    setResult(null);
    setBaseResult(null);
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
    const withCoords = (r) => ({ ...r, route_coords: r.route_coords?.length ? r.route_coords : routeCoords(network, r.route) });
    const compare = strategy !== 'base';
    setComparing(compare);
    try {
      let r;
      let base = null;
      if (mode === 'live') {
        // La base se mide primero y sin inyectar: así su copia del tráfico no lleva a la emergencia con
        // prioridad y el mapa en vivo muestra solo a la elegida. Las dos parten del mismo estado (el motor
        // detiene el reloj mientras mide; entre una medición y la otra pasa a lo más un paso de la simulación).
        if (compare) base = await postTrip({ ...body, strategy: 'base', inject: false });
        r = await postTrip(body);
      } else {
        const args = { network, signals, frame: frameRef.current, origin, dest, vehicleType };
        if (compare) base = offlineTrip({ ...args, strategy: 'base' });
        r = offlineTrip({ ...args, strategy });
      }
      if (base) {
        base = withCoords(base);
        // Sin API ya trae su línea de tiempo; en vivo se arma con lo que midió el motor. Se anima con la misma
        // partida que la elegida, así las dos emergencias corren lado a lado.
        if (!base.timeline) base = { ...base, timeline: measuredTimeline(network, base), replay: true };
        base = { ...base, vehicle_id: `${base.vehicle_id}_base`, t_start: r.t_start ?? base.t_start };
      }
      const res = withCoords(r);
      setBaseResult(base);
      setResult(res);
      setStatus('done');
      // Flota (C1): cada emergencia que entra a la simulación en vivo queda con nombre, color y ruta propios,
      // y sigue en el mapa aunque se despache otra.
      if (res.injected) {
        const n = (fleetCount.current[res.vehicle_type] = (fleetCount.current[res.vehicle_type] || 0) + 1);
        setFleet((f) => [...f, fleetEntry(res, n, fleetIndex.current++)]);
      }
    } catch (err) {
      // Sin restos del viaje anterior: si la base se midió pero la estrategia falló, no queda una
      // comparación vieja en pantalla junto al error.
      setResult(null);
      setBaseResult(null);
      setError(err.message || 'No se pudo medir el viaje.');
      setStatus('error');
    }
  }, [origin, dest, network, signals, vehicleType, strategy, mode]);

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
    baseResult,
    comparing,
    fleet,
    pruneFleet,
    error,
    startPicking,
    pickAt,
    dispatch,
    clear,
  };
}
