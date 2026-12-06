// Contador de impacto de la sesión (F4, docs/handoff-funcionalidades.md).
//
// Cada despacho con vista comparativa trae el mismo viaje medido sin prioridad (`baseResult`, inject: false) y con
// la estrategia elegida (`result`), sobre el mismo estado del tráfico. El ahorro de ese despacho es
//   ahorro_s = baseResult.delay_s − result.delay_s
// y se acumula una sola vez por despacho. La clave es vehicle_id + instante + origen + destino: el API numera los
// vehicle_id desde 1 cada vez que se reinicia, así que el id solo no basta (los ids viejos quedan en localStorage). Un ahorro negativo también se suma: si una estrategia
// empeora, el contador lo muestra. Se guarda en localStorage para que sobreviva a una recarga de la pestaña.
// `extra`: ahorros que llegan de otras fuentes (p. ej. el turno de llamadas SAMU, F2): [{ id, saved_s }], con un id
// único y estable (que incluya el instante); pasar un arreglo memorizado para no recorrerlo en cada render.
import { useCallback, useEffect, useState } from 'react';
import { BASELINE } from './useTrip.js';

const KEY = 'sandbox-impacto-v2'; // v2: clave compuesta (la v1 guardaba solo vehicle_id)
const NO_EXTRA = [];
const EMPTY = { ids: [], saved: 0, n: 0, worse: 0 };

function load() {
  try {
    const v = JSON.parse(localStorage.getItem(KEY));
    return v && Array.isArray(v.ids) ? v : EMPTY;
  } catch {
    return EMPTY;
  }
}

// ¿result y base son el mismo despacho? (mismo instante, mismo origen y destino)
const samePair = (r, b) =>
  r && b && r.t_start === b.t_start && r.origin_node === b.origin_node && r.dest_node === b.dest_node;

export function useImpact(trip, extra = NO_EXTRA) {
  const [st, setSt] = useState(load);

  const add = useCallback((id, saved) => {
    if (!id || !Number.isFinite(saved)) return;
    setSt((prev) =>
      prev.ids.includes(id)
        ? prev
        : { ids: [...prev.ids, id].slice(-1000), saved: prev.saved + saved, n: prev.n + 1, worse: prev.worse + (saved < 0 ? 1 : 0) },
    );
  }, []);

  useEffect(() => {
    const r = trip.result;
    const b = trip.baseResult;
    if (!r || r.estimate || r.strategy === BASELINE.value || !samePair(r, b)) return;
    add(`${r.vehicle_id}@${r.t_start}@${r.origin_node}-${r.dest_node}`, b.delay_s - r.delay_s);
  }, [trip.result, trip.baseResult, add]);

  useEffect(() => {
    for (const e of extra) add(e.id, e.saved_s);
  }, [extra, add]);

  useEffect(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(st));
    } catch {
      /* sin localStorage: el contador vive solo en memoria */
    }
  }, [st]);

  const reset = useCallback(() => setSt(EMPTY), []);
  return { ...st, reset };
}
