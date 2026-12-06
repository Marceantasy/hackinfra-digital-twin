// Varias emergencias en la red (C1): identidad, color y estado de cada una en el frame actual.
// Todo se infiere en el navegador con lo que ya entrega el contrato 0006: la ruta de cada emergencia
// (POST /trip), su posición en el frame y la prioridad activa de cada semáforo (`preempt_edge`).

// Colores de la flota: distinguibles entre sí sobre el asfalto oscuro y distintos del verde, amarillo y
// rojo de las luces. El blanco de baliza queda para la ruta del viaje seleccionado.
export const FLEET_COLORS = [
  [64, 156, 255], // azul
  [255, 120, 200], // rosado
  [178, 128, 255], // violeta
  [40, 214, 200], // turquesa
  [255, 150, 60], // naranja
];
export const css = ([r, g, b], a = 1) => `rgb(${r} ${g} ${b} / ${a})`;

// Estrategias en que la emergencia pide verde en los semáforos (sim/emergency.py: PRIORITY).
export const PRIORITY_STRATEGIES = new Set(['prioridad', 'ruteo_prioridad', 'prioridad_vaciado', 'vaciado_adaptativo']);

const SHORT = { ambulancia: 'Amb', bomberos: 'Bom' };
const LONG = { ambulancia: 'Ambulancia', bomberos: 'Bomberos' };
const STOPPED_MS = 0.5; // m/s: por debajo de esto se considera detenida
const GONE_S = 20; // segundos simulados que una emergencia que ya llegó sigue en la lista

// Entrada nueva de la flota a partir del resultado de POST /trip. n: número correlativo por tipo.
export function fleetEntry(result, n, index) {
  return {
    id: result.vehicle_id,
    vehicle_type: result.vehicle_type,
    strategy: result.strategy,
    label: `${LONG[result.vehicle_type] ?? result.vehicle_type} ${n}`,
    short: `${SHORT[result.vehicle_type] ?? 'E'} ${n}`,
    color: FLEET_COLORS[index % FLEET_COLORS.length],
    route: (result.route || []).map(String),
    route_coords: result.route_coords,
    t_start: result.t_start ?? 0,
    t_real_s: result.t_real_s,
    priority: PRIORITY_STRATEGIES.has(result.strategy),
  };
}

// Distancia (m, aproximada) de un punto a una polilínea [[lon, lat], ...].
function distToPath([x, y], path) {
  const k = Math.cos((y * Math.PI) / 180) * 111320;
  let best = Infinity;
  for (let i = 1; i < path.length; i++) {
    const [ax, ay] = path[i - 1];
    const [bx, by] = path[i];
    const dx = (bx - ax) * k;
    const dy = (by - ay) * 111320;
    const px = (x - ax) * k;
    const py = (y - ay) * 111320;
    const len2 = dx * dx + dy * dy;
    const t = len2 > 0 ? Math.max(0, Math.min(1, (px * dx + py * dy) / len2)) : 0;
    best = Math.min(best, Math.hypot(px - t * dx, py - t * dy));
  }
  return best;
}

// Índice del arco de la ruta donde va el vehículo. Busca desde el último conocido hacia adelante (nunca
// retrocede), así una ruta que pasa dos veces cerca del mismo punto no confunde el tramo.
function edgeIndex(edges, pos, from = 0) {
  let best = from;
  let bestD = Infinity;
  for (let i = from; i < Math.min(edges.length, from + 6); i++) {
    const d = edges[i] ? distToPath(pos, edges[i].path) : Infinity;
    if (d < bestD - 0.5) {
      bestD = d;
      best = i;
    }
  }
  return best;
}

// Estado de toda la flota en el frame actual.
// memo: Map persistente (useRef) con el último arco conocido y si ya se vio en un frame cada emergencia.
// Devuelve [{ ...entrada, status, eta_s, node, holder, edgeId }] y la lista de cruces en espera.
//   status: 'por-salir' | 'en-camino' | 'con-prioridad' | 'esperando' | 'en-fila' | 'llego'
export function fleetState(fleet, { frame, network, memo }) {
  if (!fleet.length || !network) return { items: [], waiting: [] };
  const vehById = new globalThis.Map((frame?.vehicles || []).map((v) => [v.id, v]));
  const sigById = new globalThis.Map((frame?.signals || []).map((s) => [String(s.node_id), s]));
  const queueById = new globalThis.Map((frame?.edges || []).map((e) => [String(e.edge_id), e.queue || 0]));
  const t = frame?.t ?? 0;

  // Primero, dónde va cada una (para saber de quién es cada prioridad activa).
  const base = fleet.map((f) => {
    const m = memo.get(f.id) || { k: 0, seen: false, arrivedAt: null };
    memo.set(f.id, m);
    const edges = f.route.map((id) => network.byId.get(id));
    const veh = vehById.get(f.id);
    if (veh) {
      m.seen = true;
      m.arrivedAt = null;
      m.k = edgeIndex(edges, [veh.lon, veh.lat], m.k);
    } else if (m.seen && m.arrivedAt == null) {
      m.arrivedAt = t;
    }
    const edge = edges[m.k];
    return { f, m, veh, edge };
  });
  // Un cruce agrupado (decisión 0016) son varios nodos del motor con un solo controlador: la prioridad se
  // lee en todo el grupo. clusters: id del grupo -> nodos.
  const groupOf = clusterIndex(network);
  // ¿De qué emergencia es la prioridad dada a este acceso? La que lo tiene en su ruta y todavía no lo pasa.
  const ownerOf = (edgeId) => {
    for (const b of base) {
      if (!b.veh) continue;
      const i = b.f.route.indexOf(edgeId);
      if (i >= b.m.k) return b.f;
    }
    return null;
  };
  // Prioridades activas por grupo, y la última emergencia que tuvo la de cada grupo (memo, por si ya cruzó).
  const activeByGroup = new globalThis.Map();
  for (const s of sigById.values()) {
    if (!s.preempt || s.preempt_edge == null) continue;
    const g = groupOf.get(String(s.node_id)) ?? String(s.node_id);
    const owner = ownerOf(String(s.preempt_edge));
    if (!activeByGroup.has(g)) activeByGroup.set(g, []);
    activeByGroup.get(g).push({ edge: String(s.preempt_edge), owner });
    if (owner) memo.set(`g:${g}`, { id: owner.id, label: owner.label, short: owner.short, color: owner.color, t });
  }

  const items = [];
  const waiting = [];
  for (const { f, m, veh, edge } of base) {
    const eta_s = f.t_start + f.t_real_s - t;
    let status = 'en-camino';
    let node = null;
    let holder = null;
    let passed = false;
    if (!veh) {
      status = m.seen ? 'llego' : 'por-salir';
      // Se quita de la lista un rato después de llegar (o si la simulación se reinició y nunca apareció).
      if ((m.seen && t - m.arrivedAt > GONE_S) || (!m.seen && (t < f.t_start - 5 || eta_s < -GONE_S))) continue;
    } else if (edge) {
      const nodeId = edge.v;
      const g = groupOf.get(nodeId) ?? nodeId;
      node = network.nodeById.get(nodeId) || { id: nodeId };
      const active = activeByGroup.get(g) || [];
      const stopped = (veh.speed ?? 0) < STOPPED_MS;
      const last = memo.get(`g:${g}`);
      if (active.some((a) => a.edge === edge.id)) {
        status = 'con-prioridad';
      } else if (f.priority && active.length) {
        // La prioridad del cruce siguiente la tiene otro acceso: espera su turno.
        status = 'esperando';
        holder = active.find((a) => a.owner && a.owner.id !== f.id)?.owner || null;
      } else if (f.priority && stopped && last && last.id !== f.id && t - last.t < HOLD_MEMORY_S) {
        // Detenida en un cruce donde otra emergencia acaba de pasar con prioridad: es su turno, pero el
        // semáforo todavía no se lo da (así se ve el caso borde B1 mientras el motor no vuelve a pedirlo).
        status = 'esperando';
        holder = last;
      } else if (stopped) {
        status = 'en-fila';
      }
      passed = status === 'esperando' && !active.length; // la que tenía la prioridad ya cruzó
      if (status === 'esperando') waiting.push({ node, by: f, holder, passed });
      // Con la cola del arco vacía y detenida, no es fila: es el rojo (o un pare).
      if (status === 'en-fila' && (queueById.get(edge.id) || 0) <= 1) status = 'en-rojo';
    }
    items.push({ ...f, status, eta_s, node, holder, passed, edgeId: edge?.id ?? null });
  }
  return { items, waiting };
}

const HOLD_MEMORY_S = 90; // cuánto se recuerda quién tuvo la prioridad de un cruce

let clusterCache = { network: null, map: null };
function clusterIndex(network) {
  if (clusterCache.network === network) return clusterCache.map;
  const map = new globalThis.Map();
  for (const c of network.controlled || []) for (const id of c.nodes || [c.id]) map.set(String(id), String(c.id));
  clusterCache = { network, map };
  return map;
}

export const STATUS_LABEL = {
  'por-salir': 'Por salir',
  'en-camino': 'En camino',
  'con-prioridad': 'Con prioridad',
  esperando: 'Esperando prioridad',
  'en-fila': 'En fila',
  'en-rojo': 'Detenida en rojo',
  llego: 'Llegó',
};
