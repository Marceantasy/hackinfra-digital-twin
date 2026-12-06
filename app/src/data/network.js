// Prepara network.geojson (contrato 0006) para las capas del mapa.

export function prepareNetwork(geojson) {
  const edges = [];
  const nodes = [];
  for (const f of geojson.features) {
    const p = f.properties || {};
    if (f.geometry?.type === 'LineString') {
      edges.push({
        id: String(p.edge_id),
        u: String(p.u),
        v: String(p.v),
        name: p.name || null,
        lanes: Number(p.lanes) || 1,
        maxspeed: Number(p.maxspeed_kmh) || null,
        length: Number(p.length_m) || null,
        storage: Number(p.storage_veh) || null,
        path: f.geometry.coordinates,
      });
    } else if (f.geometry?.type === 'Point') {
      nodes.push({ id: String(p.node_id), control: p.control || 'none', position: f.geometry.coordinates });
    }
  }

  // Calles de doble sentido: cada sentido se dibuja desplazado a su derecha para que no se tapen.
  const pairs = new Set(edges.map((e) => `${e.u}>${e.v}`));
  for (const e of edges) e.twoWay = pairs.has(`${e.v}>${e.u}`);

  const byId = new Map(edges.map((e) => [e.id, e]));
  const nodeById = new Map(nodes.map((n) => [n.id, n]));

  // Nombre de cada cruce a partir de las calles que llegan a él ("Irarrázaval / Pedro de Valdivia").
  const streetsAt = new Map();
  for (const e of edges) {
    if (!e.name) continue;
    for (const n of [e.u, e.v]) {
      if (!streetsAt.has(n)) streetsAt.set(n, new Set());
      streetsAt.get(n).add(e.name);
    }
  }
  for (const n of nodes) {
    const names = [...(streetsAt.get(n.id) || [])];
    n.name = names.length ? names.slice(0, 2).join(' / ') : null;
  }

  // Un cruce = un semáforo: los nodos con semáforo a menos de CLUSTER_M se dibujan como un solo ícono
  // (mismo criterio que data/build_demo.py, donde además comparten controlador).
  const controlled = [...clusterSignals(nodes.filter((n) => n.control === 'signal')),
    ...nodes.filter((n) => n.control === 'stop' || n.control === 'give_way')];
  const count = (c) => controlled.filter((n) => n.control === c).length;

  for (const c of controlled) {
    const names = new Set();
    for (const id of c.nodes || [c.id]) for (const s of streetsAt.get(id) || []) names.add(s);
    c.name = names.size ? [...names].slice(0, 2).join(' / ') : null;
  }

  let minLon = Infinity, minLat = Infinity, maxLon = -Infinity, maxLat = -Infinity;
  for (const e of edges) {
    for (const [lon, lat] of e.path) {
      if (lon < minLon) minLon = lon;
      if (lon > maxLon) maxLon = lon;
      if (lat < minLat) minLat = lat;
      if (lat > maxLat) maxLat = lat;
    }
  }

  return {
    edges,
    byId,
    nodes,
    nodeById,
    controlled,
    bounds: [[minLon, minLat], [maxLon, maxLat]],
    stats: { edges: edges.length, signals: count('signal'), stops: count('stop'), giveWays: count('give_way') },
  };
}

export const CLUSTER_M = 35;

function distM([lon1, lat1], [lon2, lat2]) {
  const k = Math.cos((((lat1 + lat2) / 2) * Math.PI) / 180);
  return Math.hypot((lon1 - lon2) * k, lat1 - lat2) * 111320;
}

function clusterSignals(signals) {
  const parent = signals.map((_, i) => i);
  const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])));
  for (let i = 0; i < signals.length; i++)
    for (let j = i + 1; j < signals.length; j++)
      if (distM(signals[i].position, signals[j].position) < CLUSTER_M) parent[find(i)] = find(j);
  const groups = new Map();
  signals.forEach((s, i) => {
    const r = find(i);
    if (!groups.has(r)) groups.set(r, []);
    groups.get(r).push(s);
  });
  return [...groups.values()].map((g) => ({
    id: g[0].id,
    control: 'signal',
    nodes: g.map((s) => s.id),
    position: [g.reduce((a, s) => a + s.position[0], 0) / g.length, g.reduce((a, s) => a + s.position[1], 0) / g.length],
  }));
}

// Cruce más cercano a un punto (distancia equirectangular; basta para un radio de ~1 km).
export function nearestNode(network, [lon, lat]) {
  const k = Math.cos((lat * Math.PI) / 180);
  let best = null;
  let bestD = Infinity;
  for (const n of network.nodes) {
    const dx = (n.position[0] - lon) * k;
    const dy = n.position[1] - lat;
    const d = dx * dx + dy * dy;
    if (d < bestD) [best, bestD] = [n, d];
  }
  return best;
}

export function edgeLabel(edge) {
  return edge?.name || `Arco ${edge?.id ?? '—'}`;
}

export function nodeLabel(node, fallbackId) {
  return node?.name || `Cruce ${node?.id ?? fallbackId ?? '—'}`;
}

// Coordenadas de una ruta (lista de edge_id) a partir de la geometría de la red.
export function routeCoords(network, route = []) {
  const coords = [];
  for (const id of route) {
    const e = network.byId.get(String(id));
    if (e) coords.push(...e.path);
  }
  return coords;
}

// Punto de la calle más cercano a un clic (proyección sobre los tramos de cada arco). El marcador A/B queda
// donde se hizo clic, pegado a la calle; el motor parte y termina en el cruce más cercano a ese punto.
export function snapToStreet(network, [lon, lat]) {
  const k = Math.cos((lat * Math.PI) / 180);
  let best = null;
  let bestD = Infinity;
  for (const e of network.edges) {
    for (let i = 1; i < e.path.length; i++) {
      const [ax, ay] = [e.path[i - 1][0] * k, e.path[i - 1][1]];
      const [bx, by] = [e.path[i][0] * k, e.path[i][1]];
      const [px, py] = [lon * k, lat];
      const L = (bx - ax) ** 2 + (by - ay) ** 2;
      const t = L ? Math.max(0, Math.min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L)) : 0;
      const [qx, qy] = [ax + t * (bx - ax), ay + t * (by - ay)];
      const d = (px - qx) ** 2 + (py - qy) ** 2;
      if (d < bestD) [best, bestD] = [[qx / k, qy], d];
    }
  }
  return best;
}
