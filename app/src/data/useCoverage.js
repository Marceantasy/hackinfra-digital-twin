// Isócronas de cobertura (F1): desde una base (o un punto con clic), cuánto tarda una emergencia en llegar a
// cada calle con el tráfico de ahora, sin y con prioridad. Lee GET /coverage cada 5 s (docs/handoff-funcionalidades.md).
import { useCallback, useEffect, useMemo, useState } from 'react';
import { API_URL } from './useSimulation.js';

const POLL_MS = 5000;
// Bases reales (research/bases-emergencia.md, OSM).
export const COVERAGE_BASES = [
  { id: 'carabineros', label: 'Hospital de Carabineros', short: 'H. Carabineros', lat: -33.44987, lon: -70.60895, vehicle_type: 'ambulancia' },
  { id: 'cia1', label: '1.ª Cía. Bomberos de Ñuñoa', short: '1.ª Cía.', lat: -33.45266, lon: -70.6086, vehicle_type: 'bomberos' },
  { id: 'cia5', label: '5.ª Cía. Bomberos de Ñuñoa', short: '5.ª Cía.', lat: -33.46269, lon: -70.60567, vehicle_type: 'bomberos' },
];

export function useCoverage(mode) {
  const live = mode === 'live';
  // ?cobertura=carabineros|cia1|cia5 abre la capa ya activa (enlace preparado para la demo).
  const [origin, setOrigin] = useState(() => {
    const id = new URLSearchParams(window.location.search).get('cobertura');
    return COVERAGE_BASES.find((b) => b.id === id) || null;
  }); // { id, label, lat, lon, vehicle_type }
  const [prio, setPrio] = useState(false); // qué tiempos pinta el mapa
  const [picking, setPicking] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!live || !origin) return undefined;
    let cancelled = false;
    const load = async () => {
      try {
        const q = new URLSearchParams({ lat: origin.lat, lon: origin.lon, vehicle_type: origin.vehicle_type });
        const res = await fetch(`${API_URL}/coverage?${q}`);
        const body = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(typeof body.detail === 'string' ? body.detail : `el servidor respondió ${res.status}`);
        if (!cancelled) {
          setData(body);
          setError(null);
        }
      } catch (e) {
        if (!cancelled) setError(e.message);
      }
    };
    load();
    const id = setInterval(load, POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [live, origin]);

  const choose = useCallback((base) => {
    setPicking(false);
    setData(null);
    setOrigin(base);
  }, []);
  const off = useCallback(() => {
    setPicking(false);
    setOrigin(null);
    setData(null);
    setError(null);
  }, []);
  const startPicking = useCallback(() => setPicking(true), []);
  const pickAt = useCallback(
    ([lon, lat]) => choose({ id: 'clic', label: 'Punto elegido en el mapa', short: 'Punto', lat, lon, vehicle_type: 'ambulancia' }),
    [choose],
  );

  // tiempo (s) por edge_id para el modo elegido
  const times = useMemo(() => {
    const m = new globalThis.Map();
    for (const e of data?.edges || []) m.set(String(e.edge_id), prio ? e.t_prio_s : e.t_base_s);
    return m;
  }, [data, prio]);

  return {
    live,
    active: Boolean(origin),
    origin,
    prio,
    setPrio,
    picking,
    startPicking,
    pickAt,
    choose,
    off,
    data,
    times,
    thresholds: data?.thresholds_s || [120, 180, 240],
    error,
  };
}
