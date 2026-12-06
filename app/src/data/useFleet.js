import { useEffect, useMemo, useRef } from 'react';
import { fleetState } from './fleet.js';

// Estado de la flota de emergencias en el frame actual (C1). Quita de la lista las que ya llegaron hace rato.
export function useFleet(trip, frame, network) {
  const memo = useRef(new globalThis.Map());
  const { fleet, pruneFleet } = trip;
  const state = useMemo(() => fleetState(fleet, { frame, network, memo: memo.current }), [fleet, frame, network]);

  useEffect(() => {
    if (state.items.length === fleet.length) return;
    const keep = new Set(state.items.map((i) => i.id));
    for (const id of memo.current.keys()) if (!id.startsWith('g:') && !keep.has(id)) memo.current.delete(id);
    pruneFleet(keep);
  }, [state, fleet, pruneFleet]);

  return state;
}
