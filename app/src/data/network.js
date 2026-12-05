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
    controlled,
    bounds: [[minLon, minLat], [maxLon, maxLat]],
    stats: { edges: edges.length, signals: count('signal'), stops: count('stop'), giveWays: count('give_way') },
  };
}

export function edgeLabel(edge) {
  return edge?.name || `Arco ${edge?.id ?? '—'}`;
}
