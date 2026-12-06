import { useMemo } from 'react';
import DeckGL from '@deck.gl/react';
import { WebMercatorViewport } from '@deck.gl/core';
import { IconLayer, PathLayer, ScatterplotLayer } from '@deck.gl/layers';
import { PathStyleExtension } from '@deck.gl/extensions';
import { Map } from 'react-map-gl/maplibre';
import { occColor, VEHICLE } from './colors.js';
import { CONTROL_ICONS, CONTROL_LABEL } from './icons.js';
import { edgeLabel } from '../data/network.js';

// Mapa base oscuro con nombres de calles; theme.css le baja la saturación hacia el asfalto.
const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const RAIL_PX = 360;
const offsetExt = [new PathStyleExtension({ offset: true })];

function fitView(bounds) {
  const width = Math.max(320, window.innerWidth - (window.innerWidth > 900 ? RAIL_PX : 0));
  const height = Math.max(320, window.innerHeight);
  const vp = new WebMercatorViewport({ width, height });
  const { longitude, latitude, zoom } = vp.fitBounds(bounds, { padding: 56 });
  return { longitude, latitude, zoom: Math.min(zoom, 17.5), pitch: 0, bearing: 0 };
}

function tooltip({ object, layer }) {
  if (!object) return null;
  if (layer.id === 'calles') {
    const { edge, occ } = object;
    const rows = [
      `<b>${edgeLabel(edge)}</b>`,
      `<span>Ocupación</span><em>${Math.round((occ?.occupancy ?? 0) * 100)} %</em>`,
      `<span>Cola</span><em>${occ?.queue ?? 0} veh</em>`,
      `<span>Pistas</span><em>${edge.lanes}</em>`,
    ];
    if (edge.maxspeed) rows.push(`<span>Vel. máx.</span><em>${edge.maxspeed} km/h</em>`);
    return { html: rows.join(''), className: 'map-tip' };
  }
  if (layer.id === 'controles') {
    const rows = [`<b>${CONTROL_LABEL[object.control]}</b>`, `<span>Nodo</span><em>${object.id}</em>`];
    if (object.phase != null) rows.push(`<span>Fase activa</span><em>${object.phase + 1}</em>`);
    return { html: rows.join(''), className: 'map-tip' };
  }
  return null;
}

export default function MapView({ network, frame, highlightId }) {
  const initialViewState = useMemo(() => (network ? fitView(network.bounds) : null), [network]);

  // Une la geometría (estática) con el estado del frame (dinámico) por edge_id.
  const occById = useMemo(() => {
    const m = new globalThis.Map();
    if (frame) for (const e of frame.edges) m.set(String(e.edge_id), e);
    return m;
  }, [frame]);

  const phaseById = useMemo(() => {
    const m = new globalThis.Map();
    if (frame?.signals) for (const s of frame.signals) m.set(String(s.node_id), s.phase);
    return m;
  }, [frame]);

  const streets = useMemo(
    () => (network ? network.edges.map((edge) => ({ edge, occ: occById.get(edge.id) })) : []),
    [network, occById],
  );

  const controls = useMemo(
    () => (network ? network.controlled.map((n) => ({ ...n, phase: phaseById.get(n.id) ?? null })) : []),
    [network, phaseById],
  );

  const highlighted = highlightId && network?.byId.get(highlightId);

  const layers = [
    highlighted &&
      new PathLayer({
        id: 'resalte',
        data: [highlighted],
        getPath: (e) => e.path,
        getColor: [242, 165, 65, 90],
        getWidth: 26,
        widthUnits: 'pixels',
        capRounded: true,
        jointRounded: true,
      }),
    new PathLayer({
      id: 'calles',
      data: streets,
      getPath: (d) => d.edge.path,
      getColor: (d) => occColor(d.occ?.occupancy ?? 0),
      getWidth: (d) => d.edge.lanes * 3.2,
      widthUnits: 'meters',
      widthMinPixels: 2,
      widthMaxPixels: 12,
      capRounded: true,
      jointRounded: true,
      extensions: offsetExt,
      getOffset: (d) => (d.edge.twoWay ? 0.6 : 0),
      pickable: true,
      autoHighlight: true,
      highlightColor: [255, 248, 236, 90],
      transitions: { getColor: 220 },
    }),
    new ScatterplotLayer({
      id: 'vehiculos',
      data: frame?.vehicles || [],
      getPosition: (v) => [v.lon, v.lat],
      getRadius: (v) => (v.special ? 6 : 1.8),
      radiusUnits: 'pixels',
      getFillColor: (v) => VEHICLE[v.special] || VEHICLE.fondo,
      stroked: true,
      getLineColor: (v) => (v.special ? [18, 17, 16, 255] : [0, 0, 0, 0]),
      lineWidthUnits: 'pixels',
      getLineWidth: (v) => (v.special ? 2 : 0),
    }),
    new IconLayer({
      id: 'controles',
      data: controls,
      getPosition: (n) => n.position,
      getIcon: (n) => CONTROL_ICONS[n.control],
      getSize: (n) => CONTROL_ICONS[n.control].size,
      sizeUnits: 'pixels',
      sizeMinPixels: 8,
      pickable: true,
    }),
  ].filter(Boolean);

  if (!initialViewState) return <div className="map-empty" />;

  return (
    <DeckGL initialViewState={initialViewState} controller layers={layers} getTooltip={tooltip}>
      <Map mapStyle={MAP_STYLE} reuseMaps attributionControl={{ compact: true }} />
    </DeckGL>
  );
}
