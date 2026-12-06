// Despacho sin API (respaldo): estimación en el navegador sobre la red del respaldo (data/demo).
// No corre el motor. Usa la red real, la programación de los semáforos (signals.json) y las filas del frame
// del respaldo en el instante del despacho. El resultado tiene la misma forma que `POST /trip`, marcado
// con `estimate: true`, más `timeline` para animar el vehículo con sus detenciones.
//
// SUPUESTOS (sin calibrar; solo para que la demo funcione sin API):
// - Espera esperada en un semáforo para un movimiento con rojo r en un ciclo C: r² / (2C) (llegada uniforme).
// - Descarga de la fila: HEADWAY_S por vehículo y pista.
// - Con prioridad semafórica no espera rojos, y el verde adelantado despeja PRIORITY_QUEUE de la fila.
// - Velocidad por defecto si el arco no la trae: DEFAULT_KMH.
import { routeCoords } from './network.js';

const DEFAULT_KMH = 30;
const HEADWAY_S = 2;
const PRIORITY_QUEUE = 0.5;
const AMBER_MAX_S = 5; // fases de esta duración o menos son el despeje entre verdes (LOST_S del motor)
// En el respaldo sin API, `vaciado_adaptativo`, `anticipada_ruteo` y `agente_ruteo` se estiman como `ruteo_prioridad`: el verde anticipado
// solo existe en el motor.
const PRIORITY = new Set(['vaciado_adaptativo', 'anticipada_ruteo', 'agente_ruteo']);
const ROUTING = new Set(['base_rojo', 'ruteo', 'anticipada_ruteo', 'agente_ruteo']);
const RED_RUN = new Set(['base_rojo']); // cruza en rojo tras RED_RUN_S en la línea (decisión 0028, SUPUESTO)
const RED_RUN_S = 8;

export const freeTime = (e) => (e.length || 0) / (((e.maxspeed || DEFAULT_KMH) * 1000) / 3600);

// Espera esperada por el rojo del movimiento in→out. null si el semáforo nunca le da verde (giro prohibido).
function signalWait(prog, inId, outId) {
  if (!prog) return 0;
  const C = prog.cycle_s || prog.phases.reduce((s, p) => s + p.green_s, 0);
  let green = 0;
  let allowed = false;
  for (const p of prog.phases) {
    if (p.movements.some((m) => String(m[0]) === inId && String(m[1]) === outId)) {
      allowed = true;
      if (p.green_s > AMBER_MAX_S) green += p.green_s;
    }
  }
  if (!allowed) return null;
  // En todas las fases (p. ej. el tramo interno de un cruce agrupado): nunca tiene rojo.
  if (prog.phases.every((p) => p.movements.some((m) => String(m[0]) === inId && String(m[1]) === outId))) return 0;
  const red = Math.max(0, C - green);
  return (red * red) / (2 * C);
}

function queueDelay(edge, queueById, factor) {
  const q = queueById.get(edge.id) || 0;
  return (q * HEADWAY_S * factor) / Math.max(1, edge.lanes || 1);
}

// Dijkstra por arcos (el estado es el arco, así se evalúa cada giro en su semáforo).
function bestRoute(network, signals, queueById, origin, dest, strategy) {
  const priority = PRIORITY.has(strategy);
  const routing = ROUTING.has(strategy);
  const redRun = RED_RUN.has(strategy);
  const qf = priority ? PRIORITY_QUEUE : 1;
  const out = new globalThis.Map();
  for (const e of network.edges) {
    if (!out.has(e.u)) out.set(e.u, []);
    out.get(e.u).push(e);
  }
  // Sin ruteo inteligente se toma el camino más rápido a flujo libre, como el ruteo base del motor.
  const cost = (e) => freeTime(e) + (routing ? queueDelay(e, queueById, qf) : 0);
  const turn = (prev, e) => {
    const w = signalWait(signals?.[prev.v], prev.id, e.id);
    if (w === null) return null;
    return routing && !priority && !redRun ? w : 0; // el GPS de referencia no cobra la espera: cruza en rojo tras una pausa
  };
  const dist = new globalThis.Map();
  const prevOf = new globalThis.Map();
  const open = [];
  for (const e of out.get(origin) || []) {
    dist.set(e.id, cost(e));
    open.push(e);
  }
  const done = new Set();
  let goal = null;
  while (open.length) {
    open.sort((a, b) => dist.get(a.id) - dist.get(b.id));
    const e = open.shift();
    if (done.has(e.id)) continue;
    done.add(e.id);
    if (e.v === dest) {
      goal = e;
      break;
    }
    for (const n of out.get(e.v) || []) {
      if (done.has(n.id)) continue;
      const t = turn(e, n);
      if (t === null) continue;
      const d = dist.get(e.id) + t + cost(n);
      if (d < (dist.get(n.id) ?? Infinity)) {
        dist.set(n.id, d);
        prevOf.set(n.id, e);
        open.push(n);
      }
    }
  }
  if (!goal) return null;
  const route = [];
  for (let e = goal; e; e = prevOf.get(e.id)) route.unshift(e);
  return route;
}

let tripN = 0;

export function offlineTrip({ network, signals, frame, origin, dest, vehicleType, strategy }) {
  if (origin.id === dest.id) throw new Error('El origen y el destino son el mismo cruce.');
  const queueById = new globalThis.Map((frame?.edges || []).map((e) => [String(e.edge_id), e.queue || 0]));
  const route = bestRoute(network, signals, queueById, origin.id, dest.id, strategy);
  if (!route) throw new Error('No hay ruta entre esos dos puntos en el mapa.');

  const priority = PRIORITY.has(strategy);
  const qf = priority ? PRIORITY_QUEUE : 1;
  const timeline = [];
  const waits = [];
  const preempted = [];
  let t = 0;
  let tFree = 0;
  let slowest = null;
  route.forEach((e, i) => {
    const free = freeTime(e);
    tFree += free;
    timeline.push({ kind: 'move', path: e.path, t0: t, t1: t + free });
    t += free;
    const next = route[i + 1];
    if (!next) return;
    const prog = signals?.[e.v];
    const redBase = signalWait(prog, e.id, next.id) || 0; // la espera que tendría sin prioridad
    const redRun = RED_RUN.has(strategy);
    const red = priority ? 0 : redRun ? Math.min(redBase, RED_RUN_S) : redBase;
    const wait = red + queueDelay(e, queueById, qf);
    if (prog && priority && redBase > 0) { // solo cuenta los semáforos que de verdad le habrían dado rojo
      preempted.push({ node_id: e.v, t_start: Math.round(t), t_end: Math.round(t + Math.max(wait, 1)) });
    }
    if (wait > 0.5) {
      waits.push({ node_id: e.v, wait_s: Math.round(wait * 10) / 10 });
      timeline.push({ kind: 'wait', at: e.path[e.path.length - 1], t0: t, t1: t + wait });
      t += wait;
    }
    if (!slowest || wait + free > slowest.time) slowest = { id: e.id, time: wait + free };
  });

  tripN += 1;
  const tReal = Math.round(t * 10) / 10;
  const tFreeR = Math.round(tFree * 10) / 10;
  return {
    vehicle_id: `estimado_${tripN}`,
    vehicle_type: vehicleType,
    strategy,
    route: route.map((e) => e.id),
    route_coords: routeCoords(network, route.map((e) => e.id)),
    t_free_s: tFreeR,
    t_real_s: tReal,
    delay_s: Math.round((tReal - tFreeR) * 10) / 10,
    stops: waits.length,
    waits,
    slowest_edge: slowest?.id ?? null,
    preempted_signals: preempted,
    background: null, // sin motor no se mide el efecto en el resto del tráfico
    origin_node: origin.id,
    dest_node: dest.id,
    injected: false,
    estimate: true,
    timeline,
  };
}

// Posición del vehículo estimado a los `t` segundos de partir, siguiendo la línea de tiempo.
export function positionAt(timeline, t) {
  if (!timeline?.length) return null;
  const seg = timeline.find((s) => t < s.t1) || timeline[timeline.length - 1];
  if (seg.kind === 'wait') return seg.at;
  const f = Math.max(0, Math.min(1, (t - seg.t0) / Math.max(1e-6, seg.t1 - seg.t0)));
  const p = seg.path;
  const lens = [];
  let total = 0;
  for (let i = 1; i < p.length; i++) {
    const k = Math.cos((p[i][1] * Math.PI) / 180);
    const d = Math.hypot((p[i][0] - p[i - 1][0]) * k, p[i][1] - p[i - 1][1]);
    lens.push(d);
    total += d;
  }
  let rest = f * total;
  for (let i = 1; i < p.length; i++) {
    if (rest <= lens[i - 1] || i === p.length - 1) {
      const r = lens[i - 1] ? Math.min(1, rest / lens[i - 1]) : 1;
      return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * r, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * r];
    }
    rest -= lens[i - 1];
  }
  return p[p.length - 1];
}

// Línea de tiempo de un viaje medido por el motor (POST /trip sin inyectar, p. ej. la base de la vista
// comparativa), para animarlo junto a la emergencia en vivo. El motor entrega las esperas por cruce y el
// T_real, pero no la posición en cada instante: el vehículo se detiene en cada cruce lo que el motor midió
// y el resto del tiempo avanza por la ruta, escalando el tiempo libre de cada tramo hasta sumar T_real.
export function measuredTimeline(network, result) {
  const route = (result.route || []).map((id) => network.byId.get(String(id))).filter(Boolean);
  if (!route.length) return [];
  const waitAt = new globalThis.Map();
  for (const w of result.waits || []) if (w.wait_s > 0) waitAt.set(String(w.node_id), w.wait_s);
  // Cada espera se asigna al primer tramo de la ruta que termina en ese cruce.
  const waits = route.map((e) => {
    const w = waitAt.get(e.v) || 0;
    waitAt.delete(e.v);
    return w;
  });
  if (result.edge_times?.length) {
    // Tiempos reales por cuadra (motor): una cuadra congestionada dura lo que de verdad tardó, avanzando de a poco
    // hasta el cruce, y la espera del cruce se queda al final. Así la base no "vuela" por el taco.
    const times = new globalThis.Map(result.edge_times.map(([id, a, b]) => [String(id), [a, b]]));
    const line = [];
    route.forEach((e, i) => {
      const [a, b] = times.get(String(e.id)) || [line.length ? line[line.length - 1].t1 : 0, null];
      const t1 = b ?? a + freeTime(e);
      const wait = i < route.length - 1 ? Math.min(waits[i], Math.max(0, t1 - a - 0.5)) : 0;
      line.push({ kind: 'move', path: e.path, t0: a, t1: t1 - wait });
      if (wait > 0) line.push({ kind: 'wait', at: e.path[e.path.length - 1], t0: t1 - wait, t1 });
    });
    return line;
  }
  const free = route.map(freeTime);
  const totalFree = free.reduce((s, x) => s + x, 0) || 1;
  const totalWait = waits.reduce((s, x) => s + x, 0);
  const k = Math.max(1, ((result.t_real_s ?? totalFree) - totalWait) / totalFree);
  const timeline = [];
  let t = 0;
  route.forEach((e, i) => {
    const move = free[i] * k;
    timeline.push({ kind: 'move', path: e.path, t0: t, t1: t + move });
    t += move;
    if (waits[i] > 0 && i < route.length - 1) {
      timeline.push({ kind: 'wait', at: e.path[e.path.length - 1], t0: t, t1: t + waits[i] });
      t += waits[i];
    }
  });
  return timeline;
}
