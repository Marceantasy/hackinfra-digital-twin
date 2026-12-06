import { useEffect, useRef, useState } from 'react';
import { positionAt } from './offlineTrip.js';

// Sigue a la emergencia despachada en la simulación en vivo: 'en-ruta' mientras recorre la red y
// 'llego' cuando termina su trayecto (sale de los frames, o ya pasó su T_real). Recién entonces se
// muestran las estadísticas. Sin inyección (modo respaldo) el resultado se muestra de inmediato.
const MARGIN_S = 3;

// Sin API (resultado estimado) el vehículo se anima en el navegador con su propio reloj (× velocidad).
const OFFLINE_TICK_MS = 100;

export function useTripProgress(result, frame, { playing = true, speed = 1 } = {}) {
  const [phase, setPhase] = useState(null); // null | 'en-ruta' | 'llego'
  const [offT, setOffT] = useState(0);
  const seen = useRef(false);
  const clock = useRef({ playing, speed });
  clock.current = { playing, speed };

  useEffect(() => {
    seen.current = false;
    setOffT(0);
    setPhase(result ? (result.injected || result.estimate ? 'en-ruta' : 'llego') : null);
  }, [result]);

  useEffect(() => {
    if (!result?.estimate || phase !== 'en-ruta') return undefined;
    let last = performance.now();
    const id = setInterval(() => {
      const now = performance.now();
      const { playing: on, speed: s } = clock.current;
      const dt = ((now - last) / 1000) * (on ? s : 0);
      last = now;
      setOffT((t) => t + dt);
    }, OFFLINE_TICK_MS);
    return () => clearInterval(id);
  }, [result, phase]);

  useEffect(() => {
    if (result?.estimate && phase === 'en-ruta' && offT >= result.t_real_s) setPhase('llego');
  }, [offT, phase, result]);

  useEffect(() => {
    if (!result || phase !== 'en-ruta' || !frame || result.estimate) return;
    const inFrame = frame.vehicles?.some((v) => v.id === result.vehicle_id);
    if (inFrame) seen.current = true;
    const end = (result.t_start ?? 0) + (result.t_real_s ?? 0) + MARGIN_S;
    if ((seen.current && !inFrame) || frame.t >= end) setPhase('llego');
  }, [frame, phase, result]);

  // Sin resultado (p. ej. "Otro viaje" mientras va en camino) no hay nada que seguir: en ese render
  // `phase` todavía puede valer 'en-ruta' porque el efecto que la reinicia corre después.
  if (!result) return { phase: null, elapsed: null, ghost: null };
  if (result.estimate) {
    const pos = phase === 'en-ruta' ? positionAt(result.timeline, offT) : null;
    const ghost = pos && { id: result.vehicle_id, lon: pos[0], lat: pos[1], special: result.vehicle_type };
    return { phase, elapsed: phase === 'en-ruta' ? offT : null, ghost };
  }
  const elapsed = phase === 'en-ruta' && frame ? Math.max(0, frame.t - (result.t_start ?? frame.t)) : null;
  return { phase, elapsed, ghost: null };
}
