// m:ss (o h:mm:ss) para tiempos de viaje.
export function mmss(s) {
  if (!Number.isFinite(s)) return '—';
  const t = Math.max(0, Math.round(s));
  const h = Math.floor(t / 3600);
  const m = Math.floor((t % 3600) / 60);
  const ss = String(t % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
}

export const int = (n) => (Number.isFinite(n) ? Math.round(n).toLocaleString('es-CL') : '—');

export const vehHours = (s) =>
  Number.isFinite(s) ? (s / 3600).toLocaleString('es-CL', { maximumFractionDigits: 1 }) : '—';
