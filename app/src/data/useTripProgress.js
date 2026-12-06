import { useEffect, useRef, useState } from 'react';
import { positionAt } from './offlineTrip.js';

// Sigue a la emergencia despachada en la simulación en vivo: 'en-ruta' mientras recorre la red y
// 'llego' cuando termina su trayecto (sale de los frames, o ya pasó su T_real). Recién entonces se
// muestran las estadísticas. Sin inyección (modo respaldo) el resultado se muestra de inmediato.
const MARGIN_S = 3;

// Sin API (resultado estimado) el vehículo se anima en el navegador con su propio reloj (× velocidad).
const OFFLINE_TICK_MS = 100;

export function useTripProgress(result, frame, { playing = true, speed = 1 } = {}) {
  // La fase y el reloj se guardan junto al resultado al que pertenecen: si llega un resultado nuevo, se parte
  // de cero en el mismo render (sin arrastrar el reloj ni la fase del viaje anterior).
  const initialPhase = result ? (result.injected || result.estimate || result.replay ? 'en-ruta' : 'llego') : null;
  const [st, setSt] = useState({ result: null, phase: null, t: 0 });
  const cur = st.result === result ? st : { result, phase: initialPhase, t: 0 };
  const { phase, t: offT } = cur;
  const seen = useRef({ result: null, value: false });
  const clock = useRef({ playing, speed });
  clock.current = { playing, speed };

  // Sin API: reloj propio (× velocidad, detenido en pausa) hasta T_real.
  useEffect(() => {
    if (!result?.estimate || phase !== 'en-ruta') return undefined;
    let last = performance.now();
    const id = setInterval(() => {
      const now = performance.now();
      const { playing: on, speed: s } = clock.current;
      const dt = ((now - last) / 1000) * (on ? s : 0);
      last = now;
      setSt((prev) => {
        const base = prev.result === result ? prev : { result, phase: 'en-ruta', t: 0 };
        if (base.phase !== 'en-ruta') return base;
        const t = base.t + dt;
        return { result, phase: t >= result.t_real_s ? 'llego' : 'en-ruta', t };
      });
    }, OFFLINE_TICK_MS);
    return () => clearInterval(id);
  }, [result, phase]);

  // En vivo: llegó cuando sale de los frames, o ya pasó su T_real (respaldo por si nunca se vio en un frame).
  useEffect(() => {
    if (!result || phase !== 'en-ruta' || !frame || result.estimate || result.replay) return;
    if (seen.current.result !== result) seen.current = { result, value: false };
    const inFrame = frame.vehicles?.some((v) => v.id === result.vehicle_id);
    if (inFrame) seen.current.value = true;
    const end = (result.t_start ?? 0) + (result.t_real_s ?? 0) + MARGIN_S;
    if ((seen.current.value && !inFrame) || frame.t >= end) setSt({ result, phase: 'llego', t: 0 });
  }, [frame, phase, result]);

  // Sin resultado (p. ej. "Otro viaje" mientras va en camino) no hay nada que seguir.
  if (!result) return { phase: null, elapsed: null, ghost: null };
  // Viaje medido sin inyectar (la base de la vista comparativa, con la API): se reproduce su línea de tiempo
  // con el reloj de la simulación en vivo, que ya respeta la pausa y la velocidad. Si la simulación se
  // reinicia (el reloj vuelve atrás), se da por terminado.
  if (result.replay) {
    const t = frame ? frame.t - (result.t_start ?? frame.t) : 0;
    const done = t >= result.t_real_s || t < -MARGIN_S;
    const pos = done ? null : positionAt(result.timeline, Math.max(0, t));
    const ghost = pos && { id: result.vehicle_id, lon: pos[0], lat: pos[1], special: result.vehicle_type };
    return { phase: done ? 'llego' : 'en-ruta', elapsed: done ? null : Math.max(0, t), ghost };
  }
  if (result.estimate) {
    const pos = phase === 'en-ruta' ? positionAt(result.timeline, offT) : null;
    const ghost = pos && { id: result.vehicle_id, lon: pos[0], lat: pos[1], special: result.vehicle_type };
    return { phase, elapsed: phase === 'en-ruta' ? offT : null, ghost };
  }
  const elapsed = phase === 'en-ruta' && frame ? Math.max(0, frame.t - (result.t_start ?? frame.t)) : null;
  return { phase, elapsed, ghost: null };
}
