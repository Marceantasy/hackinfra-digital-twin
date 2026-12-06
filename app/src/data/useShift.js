// Turno de llamadas SAMU (F2): controla /calls/start, /calls/stop y lee /calls/stats (docs/handoff-funcionalidades.md).
import { useCallback, useEffect, useMemo, useState } from 'react';
import { API_URL } from './useSimulation.js';

const POLL_MS = 2000;

async function call(path, body) {
  const res = await fetch(`${API_URL}${path}`, body === undefined ? undefined : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `el servidor respondió ${res.status}`);
  return data;
}

export function useShift(mode) {
  const live = mode === 'live';
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    if (!live) return;
    try {
      setStats(await call('/calls/stats'));
    } catch (e) {
      setError(e.message);
    }
  }, [live]);

  useEffect(() => {
    if (!live) return undefined;
    refresh();
    const id = setInterval(refresh, POLL_MS);
    return () => clearInterval(id);
  }, [live, refresh]);

  const start = useCallback(async ({ rate_per_h, strategy }) => {
    setError(null);
    try {
      setStats(await call('/calls/start', { rate_per_h, strategy }));
    } catch (e) {
      setError(e.message);
    }
  }, []);

  const stop = useCallback(async () => {
    try {
      setStats(await call('/calls/stop', {}));
    } catch (e) {
      setError(e.message);
    }
  }, []);

  // Para el contador de impacto (F4): cada llamada que ya llegó aporta lo que ahorró frente a la base.
  const impactExtra = useMemo(
    () => (stats?.recent || [])
      .filter((r) => r.arrived && Number.isFinite(r.base_delay_s) && Number.isFinite(r.delay_s))
      .map((r) => ({ id: `turno:${stats.shift_id}:${r.vehicle_id}@${r.t_call}`, saved_s: r.base_delay_s - r.delay_s })),
    [stats],
  );

  // Para el mapa: el hospital y el lugar de cada llamada que todavía no termina (dest viene como [lat, lon]).
  const marks = useMemo(() => {
    if (!stats?.hospital) return null;
    const active = (stats.recent || []).filter((r) => ['ida', 'en_lugar', 'vuelta'].includes(r.phase));
    if (!stats.running && !active.length) return null;
    const [hlat, hlon] = stats.hospital.pos;
    return {
      hospital: { position: [hlon, hlat], label: stats.hospital.label },
      calls: active.map((r) => ({ n: r.n, position: [r.dest[1], r.dest[0]], phase: r.phase })),
    };
  }, [stats]);

  return { live, stats, error, start, stop, impactExtra, marks };
}
