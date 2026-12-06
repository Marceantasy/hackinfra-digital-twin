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

// Solo se ofrecen los dos métodos finales (decisión 0023). La base ("escenario actual") no se elige: es contra lo que
// se compara, con la misma demanda.
export const STRATEGIES = [
  { value: 'vaciado_adaptativo', label: 'Verde anticipado adaptativo', short: 'Verde anticipado' },
  { value: 'anticipada_ruteo', label: 'Verde anticipado con ruta A*', short: 'Anticipado + A*' },
  { value: 'agente_ruteo', label: 'Agente de IA (Velum Labs)', short: 'Agente IA' },
];
// La referencia es un GPS con tráfico (A* con las colas de ahora) cuya ambulancia cruza en rojo tras una pausa (decisión 0028).
export const BASELINE = { value: 'base_rojo', label: 'Sin el algoritmo (GPS con tráfico; cruza en rojo tras una pausa)', short: 'Actual' };
export const ALL_STRATEGIES = [BASELINE, ...STRATEGIES]; // para rotular resultados, incluida la base

async function postTrip(body) {
  const res = await fetch(`${API_URL}/trip`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : `el servidor respondió ${res.status}`;
    throw new Error(res.status === 501 ? `Esa propuesta todavía no está disponible en el simulador (${detail}).` : detail);
  }
  return data;
}

export function useTrip({ mode, network, signals, frame }) {
  const frameRef = useRef(frame); // el frame del instante del despacho, sin recrear el callback en cada tick
  frameRef.current = frame;
  const [vehicleType, setVehicleType] = useState('ambulancia');
  const [strategy, setStrategy] = useState('vaciado_adaptativo');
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

  // Limpieza total: además del viaje, vacía la flota de emergencias del front y reinicia sus contadores.
  const reset = useCallback(() => {
    clear();
    setFleet([]);
    fleetCount.current = {};
    fleetIndex.current = 0;
  }, [clear]);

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

  // Mide (y en vivo inyecta) un viaje. select: si queda como el viaje mostrado (tarjeta o comparación); los
  // escenarios de casos borde (C2) despachan varias emergencias que solo van a la flota.
  const run = useCallback(async ({ origin, dest, vehicleType, strategy, compare, select }) => {
    if (!origin || !dest || !network) return null;
    if (select) {
      setStatus('loading');
      setError(null);
      setComparing(compare);
    }
    const body = {
      vehicle_type: vehicleType,
      strategy,
      origin: [origin.position[1], origin.position[0]], // [lat, lon]
      dest: [dest.position[1], dest.position[0]],
    };
    const withCoords = (r) => ({ ...r, route_coords: r.route_coords?.length ? r.route_coords : routeCoords(network, r.route) });
    try {
      let r;
      let base = null;
      if (mode === 'live') {
        // La base se mide primero y sin inyectar: así su copia del tráfico no lleva a la emergencia con
        // prioridad y el mapa en vivo muestra solo a la elegida. Las dos parten del mismo estado (el motor
        // detiene el reloj mientras mide; entre una medición y la otra pasa a lo más un paso de la simulación).
        if (compare) base = await postTrip({ ...body, strategy: BASELINE.value, inject: false });
        r = await postTrip(body);
      } else {
        const args = { network, signals, frame: frameRef.current, origin, dest, vehicleType };
        if (compare) base = offlineTrip({ ...args, strategy: BASELINE.value });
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
      if (select) {
        setBaseResult(base);
        setResult(res);
        setStatus('done');
      }
      // Flota (C1): cada emergencia que entra a la simulación en vivo queda con nombre, color y ruta propios,
      // y sigue en el mapa aunque se despache otra.
      if (res.injected) {
        const n = (fleetCount.current[res.vehicle_type] = (fleetCount.current[res.vehicle_type] || 0) + 1);
        setFleet((f) => [...f, fleetEntry(res, n, fleetIndex.current++)]);
      }
      return res;
    } catch (err) {
      // Sin restos del viaje anterior: si la base se midió pero la estrategia falló, no queda una
      // comparación vieja en pantalla junto al error.
      if (select) {
        setResult(null);
        setBaseResult(null);
      }
      setError(err.message || 'No se pudo medir el viaje.');
      setStatus('error');
      return null;
    }
  }, [network, signals, mode]);

  const dispatch = useCallback(
    () => run({ origin, dest, vehicleType, strategy, compare: strategy !== BASELINE.value, select: true }),
    [run, origin, dest, vehicleType, strategy],
  );

  // Despacho programático (C2): de un punto [lon, lat] a otro, al cruce más cercano de cada uno.
  const launch = useCallback(
    ({ from, to, vehicleType: vt = 'ambulancia', strategy: st = 'vaciado_adaptativo', compare = false, select = false }) => {
      if (!network) return null;
      const o = nearestNode(network, from);
      const d = nearestNode(network, to);
      if (!o || !d) return null;
      if (select) {
        setOrigin({ ...o, node_position: o.position });
        setDest({ ...d, node_position: d.position });
        setPicking(null);
      }
      return run({ origin: o, dest: d, vehicleType: vt, strategy: st, compare, select });
    },
    [network, run],
  );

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
    launch,
    clear,
    reset,
  };
}
