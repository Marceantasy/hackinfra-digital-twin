// Flujo animado de las calles: "cometas" que avanzan por cada sentido con una estela en degradé.
//
// - El sentido se lee por la estela: transparente atrás → brillante adelante. Cada sentido de una calle de
//   doble mano va desplazado a su derecha, igual que la capa de calles.
// - La congestión se lee como un fluido: en una calle libre las cometas son largas, espaciadas y rápidas;
//   en una congestionada son cortas, densas y casi detenidas.
// - El color es un degradé continuo blanco → amarillo → rojo según la ocupación (occColor).
//
// Todo es visual: la velocidad y la densidad salen de la ocupación de cada arco en el frame (contrato 0006).
import { occColor } from './colors.js';

const M_PER_DEG = 111_320;
const LANE_M = 3.2; // ancho de pista usado por la capa de calles
const OFFSET_FACTOR = 0.6; // mismo desplazamiento a la derecha que la capa de calles (getOffset)
const TAIL_POINTS = 6; // vértices de cada cometa (más = degradé más suave)
const MIN_SPEED = 0.6; // m/s: una calle saturada igual "respira"
const VISUAL_SPEED = 0.7; // fracción de la velocidad máxima de la calle a la que fluye una calle vacía

// Geometría estática: cada arco como polilínea en metros locales, desplazada a la derecha si es de doble mano.
export function prepareFlow(network) {
  if (!network) return null;
  const lat0 = network.bounds ? (network.bounds[0][1] + network.bounds[1][1]) / 2 : network.edges[0].path[0][1];
  const kx = M_PER_DEG * Math.cos((lat0 * Math.PI) / 180);
  const ky = M_PER_DEG;
  const edges = [];
  for (const e of network.edges) {
    if (!e.path || e.path.length < 2) continue;
    let pts = e.path.map(([lon, lat]) => [lon * kx, lat * ky]);
    if (e.twoWay) pts = offsetRight(pts, (e.lanes || 1) * LANE_M * OFFSET_FACTOR);
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const length = cum[cum.length - 1];
    if (length < 1) continue;
    edges.push({ id: e.id, pts, cum, length, vmax: ((e.maxspeed || 40) / 3.6) * VISUAL_SPEED, progress: Math.random() * length });
  }
  return { edges, kx, ky };
}

// Desplaza una polilínea `d` metros a su derecha (normal de cada vértice = promedio de los segmentos vecinos).
function offsetRight(pts, d) {
  const n = pts.length;
  const out = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)];
    const b = pts[Math.min(n - 1, i + 1)];
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const len = Math.hypot(dx, dy) || 1;
    out.push([pts[i][0] + (dy / len) * d, pts[i][1] - (dx / len) * d]); // derecha del sentido de avance
  }
  return out;
}

function pointAt(edge, s) {
  const { pts, cum } = edge;
  let i = 1;
  while (i < cum.length - 1 && cum[i] < s) i++;
  const seg = cum[i] - cum[i - 1] || 1;
  const r = Math.max(0, Math.min(1, (s - cum[i - 1]) / seg));
  return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * r, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * r];
}

// Avanza el flujo `dt` segundos de reloj y devuelve las cometas para un PathLayer con colores por vértice.
export function stepFlow(flow, occById, dt) {
  if (!flow) return [];
  const comets = [];
  for (const edge of flow.edges) {
    const occ = Math.max(0, Math.min(1, occById.get(edge.id)?.occupancy ?? 0));
    // fluido: rápido y espaciado si está libre; lento y denso si está congestionado
    const speed = Math.max(MIN_SPEED, edge.vmax * (1 - occ) ** 1.6);
    edge.progress = (edge.progress + speed * dt) % edge.length;
    const count = Math.max(1, Math.min(14, Math.round(edge.length / 70 + (occ * edge.length) / 18)));
    const spacing = edge.length / count;
    const tail = Math.min(spacing * 0.85, 10 + speed * 3); // estela proporcional a la velocidad (larga si fluye)
    const [r, g, b] = occColor(occ);
    for (let k = 0; k < count; k++) {
      const head = (edge.progress + k * spacing) % edge.length;
      if (head < tail * 0.3) continue; // recién entrando: no dibuja una estela partida
      const path = [];
      const colors = [];
      for (let j = 0; j < TAIL_POINTS; j++) {
        const f = j / (TAIL_POINTS - 1); // 0 = cola, 1 = cabeza
        const [x, y] = pointAt(edge, Math.max(0, head - tail * (1 - f)));
        path.push([x / flow.kx, y / flow.ky]);
        colors.push([r, g, b, Math.round(255 * f ** 1.4)]);
      }
      comets.push({ path, colors });
    }
  }
  return comets;
}
