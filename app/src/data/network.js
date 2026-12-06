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

  const controlled = nodes.filter((n) => n.control !== 'none');
  const count = (c) => nodes.filter((n) => n.control === c).length;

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
