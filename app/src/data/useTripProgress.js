import { useEffect, useRef, useState } from 'react';

// Sigue a la emergencia despachada en la simulación en vivo: 'en-ruta' mientras recorre la red y
// 'llego' cuando termina su trayecto (sale de los frames, o ya pasó su T_real). Recién entonces se
// muestran las estadísticas. Sin inyección (modo respaldo) el resultado se muestra de inmediato.
const MARGIN_S = 3;

export function useTripProgress(result, frame) {
  const [phase, setPhase] = useState(null); // null | 'en-ruta' | 'llego'
  const seen = useRef(false);

  useEffect(() => {
    seen.current = false;
    setPhase(result ? (result.injected ? 'en-ruta' : 'llego') : null);
  }, [result]);

  useEffect(() => {
    if (phase !== 'en-ruta' || !frame) return;
    const inFrame = frame.vehicles?.some((v) => v.id === result.vehicle_id);
    if (inFrame) seen.current = true;
    const end = (result.t_start ?? 0) + (result.t_real_s ?? 0) + MARGIN_S;
    if ((seen.current && !inFrame) || frame.t >= end) setPhase('llego');
  }, [frame, phase, result]);

  const elapsed = phase === 'en-ruta' && frame ? Math.max(0, frame.t - (result.t_start ?? frame.t)) : null;
  return { phase, elapsed };
}
