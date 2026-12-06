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
const OCC_TAU_S = 1.5; // suavizado de la ocupación: la velocidad y el color cambian de a poco, no a saltos
const ADJUST_S = 0.35; // como mucho una cometa entra o sale por calle cada este tiempo
const FADE_S = 0.6; // las cometas que entran o salen aparecen y desaparecen en este tiempo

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
    edges.push({ id: e.id, pts, cum, length, vmax: ((e.maxspeed || 40) / 3.6) * VISUAL_SPEED, occ: null, parts: null, adjust: 0 });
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

// Punto medio del hueco más grande entre partículas (sobre una cuadra circular de largo `length`).
function largestGapMid(parts, length) {
  const ss = parts.map((p) => p.s).sort((x, y) => x - y);
  if (!ss.length) return 0;
  let best = -1;
  let at = 0;
  for (let i = 0; i < ss.length; i++) {
    const gap = (i + 1 < ss.length ? ss[i + 1] : ss[0] + length) - ss[i];
    if (gap > best) [best, at] = [gap, (ss[i] + gap / 2) % length];
  }
  return at;
}

// Cantidad de cometas que "corresponde" a una calle: más densa cuanto más congestionada.
const targetCount = (edge, occ) => Math.max(1, Math.min(14, Math.round(edge.length / 70 + (occ * edge.length) / 18)));

// Avanza el flujo `dt` segundos de reloj y devuelve las cometas para un PathLayer con colores por vértice.
// Cada cometa es una partícula PERSISTENTE (posición propia): cuando cambia la congestión no se reacomodan
// todas a la vez (eso se veía como un reinicio), sino que entran o salen de a una, con un fundido.
export function stepFlow(flow, occById, dt) {
  if (!flow) return [];
  const comets = [];
  for (const edge of flow.edges) {
    const raw = Math.max(0, Math.min(1, occById.get(edge.id)?.occupancy ?? 0));
    // en movimiento se suaviza; en pausa (dt = 0) se aplica al instante para que el color siga a la calle
    edge.occ = edge.occ == null || dt <= 0 ? raw : edge.occ + (raw - edge.occ) * (1 - Math.exp(-dt / OCC_TAU_S));
    const occ = edge.occ;
    // fluido: rápido y espaciado si está libre; lento y denso si está congestionado
    const speed = Math.max(MIN_SPEED, edge.vmax * (1 - occ) ** 1.6);
    const n = targetCount(edge, occ);
    if (!edge.parts) {
      const phase = Math.random() * edge.length;
      edge.parts = Array.from({ length: n }, (_, k) => ({ s: (phase + (k * edge.length) / n) % edge.length, a: 1, dying: false }));
    }
    for (const p of edge.parts) {
      p.s += speed * dt;
      if (p.s >= edge.length) p.s -= edge.length; // vuelve a entrar por el inicio de la cuadra
      if (dt <= 0) p.a = p.dying ? 0 : 1; // en pausa no quedan cometas a medio fundido
      else p.a = p.dying ? Math.max(0, p.a - dt / FADE_S) : Math.min(1, p.a + dt / FADE_S);
    }
    edge.parts = edge.parts.filter((p) => !(p.dying && p.a <= 0));
    edge.adjust += dt;
    const alive = edge.parts.filter((p) => !p.dying);
    if (dt <= 0 && alive.length !== n) {
      // en pausa: la densidad se ajusta de una vez (nada se mueve, así que no hay saltos que suavizar)
      edge.parts = alive;
      while (edge.parts.length > n) edge.parts.splice(edge.parts.indexOf(edge.parts.reduce((x, y) => (y.s > x.s ? y : x))), 1);
      while (edge.parts.length < n) edge.parts.push({ s: largestGapMid(edge.parts, edge.length), a: 1, dying: false });
    } else if (edge.adjust >= ADJUST_S && alive.length !== n) {
      edge.adjust = 0;
      if (alive.length < n) {
        // entra una en el hueco más grande (aparece con fundido, sin mover a las demás)
        edge.parts.push({ s: largestGapMid(alive, edge.length), a: 0, dying: false });
      } else {
        // sale la que está más cerca del final de la cuadra (se desvanece mientras sigue avanzando)
        alive.reduce((x, y) => (y.s > x.s ? y : x)).dying = true;
      }
    }
    const spacing = edge.length / Math.max(1, n);
    const tail = Math.min(spacing * 0.85, 10 + speed * 3); // estela proporcional a la velocidad (larga si fluye)
    const [r, g, b] = occColor(occ);
    for (const p of edge.parts) {
      const head = p.s;
      if (head < tail * 0.3 || p.a <= 0.01) continue; // recién entrando: no dibuja una estela partida
      const path = [];
      const colors = [];
      for (let j = 0; j < TAIL_POINTS; j++) {
        const f = j / (TAIL_POINTS - 1); // 0 = cola, 1 = cabeza
        const [x, y] = pointAt(edge, Math.max(0, head - tail * (1 - f)));
        path.push([x / flow.kx, y / flow.ky]);
        colors.push([r, g, b, Math.round(255 * p.a * f ** 1.4)]);
      }
      comets.push({ path, colors });
    }
  }
  return comets;
}
