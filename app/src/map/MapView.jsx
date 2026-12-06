import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import DeckGL from '@deck.gl/react';
import { WebMercatorViewport } from '@deck.gl/core';
import { IconLayer, PathLayer, ScatterplotLayer, TextLayer } from '@deck.gl/layers';
import { PathStyleExtension } from '@deck.gl/extensions';
import { Map } from 'react-map-gl/maplibre';
import { coverColor, occColor, VEHICLE } from './colors.js';
import { CONTROL_ICONS, CONTROL_LABEL } from './icons.js';
import { prepareFlow, stepFlow } from './flow.js';
import { edgeLabel, nodeLabel } from '../data/network.js';

// Mapa base oscuro con nombres de calles; theme.css le baja la saturación hacia el asfalto.
const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const RAIL_PX = 360;
const offsetExt = [new PathStyleExtension({ offset: true })];

const INK = [18, 17, 16, 255];
// Glow de la ruta: --sodio (#f2a541, el acento del sitio) ya mezclado con el fondo (#121110) al 15 % y al 42 %.
// Opaco a propósito: con transparencia las capas se apilan en los vértices y se ven "cuentas" más oscuras.
const GLOW_HALO = [52, 39, 23];
const GLOW_NUCLEO = [112, 79, 37];
const PASO = [76, 195, 138, 230];
const FRENO = [224, 69, 58];
// Sirena: el círculo alterna entre rojo y azul sobre la ambulancia o el carro de bomberos.
const SIRENA = [[235, 40, 40], [40, 110, 255]];
const SIRENA_MS = 300; // medio ciclo de la baliza (tiempo de reloj, no simulado)
const MOVE_MS = 250;
// Luces de semáforo por acceso: verde, amarillo (fase de despeje tras su verde) y rojo, en tiempo real.
const LUZ = { verde: [60, 220, 110], amarillo: [255, 200, 0], rojo: [230, 40, 40] };
const AMBER_MAX_S = 5; // fases de esta duración o menos son el despeje entre verdes (LOST_S del motor)
const LUZ_BACK_M = 9; // la luz se dibuja a esta distancia antes del cruce, sobre el acceso

// Las transiciones de deck.gl interpolan la posición por índice del arreglo, no por id: si sale o entra un vehículo
// (o cambia el orden), cada uno se animaría desde la posición del que ocupaba su índice antes y "saltaría" por el
// mapa. Por eso los datos van ordenados por id y, en el render en que cambia el conjunto de ids, no hay transición.
function useMoveTransition(ids) {
  const key = ids.join('|');
  const prev = useRef(key);
  const same = prev.current === key;
  useEffect(() => {
    prev.current = key;
  }, [key]);
  return same ? { getPosition: MOVE_MS } : {};
}
const compareId = (a, b) => (String(a.id) < String(b.id) ? -1 : String(a.id) > String(b.id) ? 1 : 0);

// Punto a "back_m" metros antes del final de un tramo (donde está la línea de detención).
function stopLinePoint(path, backM) {
  let rest = backM;
  for (let i = path.length - 1; i > 0; i--) {
    const [b, a] = [path[i], path[i - 1]];
    const k = Math.cos((b[1] * Math.PI) / 180);
    const segM = Math.hypot((b[0] - a[0]) * k, b[1] - a[1]) * 111320;
    if (segM >= rest) {
      const t = rest / segM;
      return [b[0] + (a[0] - b[0]) * t, b[1] + (a[1] - b[1]) * t];
    }
    rest -= segM;
  }
  return path[0];
}

function lightState(prog, sig, edgeId) {
  const phase = sig?.phase;
  if (!prog || phase == null) return null;
  // Prioridad activa (el motor fuerza el verde para la emergencia): su acceso en verde (o en rojo mientras dura
  // el despeje de 4 s), el resto en rojo; el que venía en verde pasa por amarillo durante el despeje.
  if (sig.preempt && sig.preempt_edge != null) {
    if (String(sig.preempt_edge) === edgeId) return sig.preempt_green ? 'verde' : 'rojo';
    if (!sig.preempt_green) {
      const normal = lightState(prog, { phase }, edgeId);
      return normal === 'verde' ? 'amarillo' : 'rojo';
    }
    return 'rojo';
  }
  const n = prog.phases.length;
  const has = (p) => prog.phases[p].movements.some((mv) => String(mv[0]) === edgeId);
  const p = prog.phases[phase];
  if (!p) return null;
  if (p.green_s <= AMBER_MAX_S) return has((phase - 1 + n) % n) ? 'amarillo' : 'rojo';
  return has(phase) ? 'verde' : 'rojo';
} // suaviza el paso entre frames (la API manda uno cada 0,25 s)

// Encuadre de unos límites [[oeste, sur], [este, norte]] en un mapa de `size` px (por defecto, el escenario
// completo al lado del riel; la vista comparativa pasa el tamaño de cada mitad).
export function fitView(bounds, size = null) {
  const width = Math.max(240, size?.width ?? window.innerWidth - (window.innerWidth > 900 ? RAIL_PX : 0));
  const height = Math.max(240, size?.height ?? window.innerHeight);
  const vp = new WebMercatorViewport({ width, height });
  const { longitude, latitude, zoom } = vp.fitBounds(bounds, { padding: 56 });
  return { longitude, latitude, zoom: Math.min(zoom, 17.5), pitch: 0, bearing: 0 };
}

const tip = (rows) => ({ html: rows.join(''), className: 'map-tip' });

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
    return tip(rows);
  }
  if (layer.id === 'controles') {
    const rows = [`<b>${CONTROL_LABEL[object.control]}</b>`, `<span>Cruce</span><em>${nodeLabel(object)}</em>`];
    if (object.phase != null) rows.push(`<span>Fase activa</span><em>${object.phase + 1}</em>`);
    return tip(rows);
  }
  if (layer.id === 'esperas') {
    return tip([
      `<b>${nodeLabel(object.node, object.node_id)}</b>`,
      `<span>Espera de la emergencia</span><em>${Math.round(object.wait_s)} s</em>`,
    ]);
  }
  if (layer.id === 'en-espera') {
    const rows = [`<b>${nodeLabel(object.node)}</b>`, `<span>Esperando prioridad</span><em>${object.by.label}</em>`];
    if (object.holder) rows.push(`<span>${object.passed ? 'Pasó' : 'Pasa'} primero</span><em>${object.holder.label}</em>`);
    return tip(rows);
  }
  return null;
}

const FLOW_FPS = 30;

// viewState/onViewStateChange (opcionales): vista controlada desde afuera, para que las dos mitades de la
// vista comparativa se muevan juntas. hideVehicleIds: emergencias del frame que no van en este mapa (la base
// no muestra a la elegida). noPreempt: dibuja las luces sin el verde forzado de la prioridad.
// fleet: estado de las emergencias en la red (useFleet): cada una con su color, ruta y etiqueta, y los cruces
// donde alguna espera prioridad.
export default function MapView({
  fleet = null,
  network,
  signals,
  frame,
  highlightId,
  trip,
  ghost = null,
  arrived = true,
  animate = true,
  viewState = null,
  onViewStateChange = null,
  hideVehicleIds = null,
  noPreempt = false,
  coverage = null,
  shiftMarks = null,
}) {
  // La vista se encuadra una vez por red (por sus límites): si la red se vuelve a pedir (reconexión del
  // WebSocket, reinicio de la simulación) el mapa no salta y los clics siguen donde el usuario los ve.
  const boundsKey = network ? JSON.stringify(network.bounds) : null;
  const initialViewState = useMemo(() => (boundsKey ? fitView(JSON.parse(boundsKey)) : null), [boundsKey]);

  // Props estables para deck.gl (un objeto nuevo en cada frame reinicia el controlador).
  // Clic en el mapa: para el despacho (A/B) o para el origen de las isócronas (F1).
  const coverPicking = Boolean(coverage?.picking) && !trip?.picking;
  const picking = Boolean(trip?.picking) || coverPicking;
  const controller = useMemo(() => ({ doubleClickZoom: !picking }), [picking]);

  // Elegir A/B con clic nativo sobre el contenedor: el reconocedor de "tap" de deck.gl pierde clics
  // de forma intermitente mientras llegan frames. Se ignoran los arrastres (> 5 px).
  const deckRef = useRef(null);
  const downAt = useRef(null);

  // Tooltip propio en vez de getTooltip: el de deck.gl solo se recalcula al mover el mouse, así que al
  // arrastrar, hacer zoom o salir del mapa quedaba pegado en la última calle. Se borra en esos casos.
  const [hover, setHover] = useState(null);
  const onHover = useCallback((info) => {
    const t = info.object ? tooltip(info) : null;
    setHover(t ? { x: info.x, y: info.y, html: t.html } : null);
  }, []);
  const clearHover = useCallback(() => setHover(null), []);
  const onInteractionStateChange = useCallback(
    ({ isDragging, isPanning, isZooming, isRotating }) => {
      if (isDragging || isPanning || isZooming || isRotating) setHover(null);
    },
    [],
  );
  const onPointerDown = useCallback((e) => {
    downAt.current = [e.clientX, e.clientY];
  }, []);
  const onContainerClick = useCallback(
    (e) => {
      if (!(trip?.picking || coverPicking) || !downAt.current) return;
      const [x0, y0] = downAt.current;
      if (Math.hypot(e.clientX - x0, e.clientY - y0) > 5) return;
      const deck = deckRef.current?.deck;
      const viewport = deck?.getViewports()[0];
      if (!viewport) return;
      const rect = e.currentTarget.getBoundingClientRect();
      const [lon, lat] = viewport.unproject([e.clientX - rect.left, e.clientY - rect.top]);
      if (trip?.picking) trip.pickAt([lon, lat]);
      else coverage.pickAt([lon, lat]);
    },
    [trip, coverage, coverPicking],
  );
  const getCursor = useCallback(
    ({ isDragging, isHovering }) => (picking ? 'crosshair' : isDragging ? 'grabbing' : isHovering ? 'pointer' : 'grab'),
    [picking],
  );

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
  const sigById = useMemo(() => {
    const m = new globalThis.Map();
    if (frame?.signals)
      for (const s of frame.signals) m.set(String(s.node_id), noPreempt ? { ...s, preempt: false, preempt_edge: null } : s);
    return m;
  }, [frame, noPreempt]);

  const streets = useMemo(
    () => (network ? network.edges.map((edge) => ({ edge, occ: occById.get(edge.id) })) : []),
    [network, occById],
  );

  // Flujo animado (flow.js): cometas con estela en degradé que muestran el sentido y la congestión.
  // Corre a ~30 fps de reloj, aparte de los frames de la API (4 por segundo); se detiene en pausa.
  const flowRef = useRef(null);
  const occRef = useRef(occById);
  occRef.current = occById;
  const [comets, setComets] = useState([]);
  useEffect(() => {
    flowRef.current = prepareFlow(network);
  }, [network]);
  useEffect(() => {
    if (!network) return undefined;
    let raf;
    let last = performance.now();
    let drawnOcc = null; // en pausa solo se recalcula cuando llega un frame nuevo (critic de la #30 y de la #33)
    const tick = (now) => {
      const dt = (now - last) / 1000;
      if (dt >= 1 / FLOW_FPS && (animate || drawnOcc !== occRef.current)) {
        last = now;
        drawnOcc = occRef.current;
        setComets(stepFlow(flowRef.current, occRef.current, animate ? Math.min(dt, 0.2) : 0));
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [network, animate]);

  const controls = useMemo(
    () => (network ? network.controlled.map((n) => ({ ...n, phase: phaseById.get(n.id) ?? null })) : []),
    [network, phaseById],
  );

  const highlighted = highlightId && network?.byId.get(highlightId);

  // Viaje de emergencia: ruta, cruces donde esperó, semáforos que dieron prioridad y marcadores A/B.
  const result = trip?.result;
  const waitNodes = useMemo(() => {
    if (!result?.waits || !network) return [];
    return result.waits
      .filter((w) => w.wait_s > 0)
      .map((w) => ({ ...w, node: network.nodeById.get(String(w.node_id)) }))
      .filter((w) => w.node);
  }, [result, network]);
  const preempted = useMemo(() => {
    if (!result?.preempted_signals || !network) return [];
    return result.preempted_signals.map((p) => network.nodeById.get(String(p.node_id))).filter(Boolean);
  }, [result, network]);
  const markers = [
    trip?.origin && { label: 'A', position: trip.origin.position },
    trip?.dest && { label: 'B', position: trip.dest.position },
  ].filter(Boolean);
  // Accesos con semáforo (sin los tramos internos de un cruce agrupado) y su luz en este frame.
  const approaches = useMemo(() => {
    if (!network || !signals) return [];
    const clusterOf = new globalThis.Map();
    for (const c of network.controlled) for (const id of c.nodes || [c.id]) clusterOf.set(id, c.id);
    return network.edges
      .filter((e) => signals[e.v] && clusterOf.has(e.v) && clusterOf.get(e.u) !== clusterOf.get(e.v))
      .map((e) => ({ id: e.id, node: e.v, position: stopLinePoint(e.path, LUZ_BACK_M) }));
  }, [network, signals]);
  const lights = useMemo(
    () =>
      approaches
        .map((a) => ({ ...a, state: lightState(signals?.[a.node], sigById.get(a.node), a.id) }))
        .filter((a) => a.state),
    [approaches, signals, sigById],
  );
  // ghost: vehículo estimado sin API (no viene en los frames del respaldo); se dibuja igual que una emergencia real.
  const emergency =
    ghost && ghost.id === result?.vehicle_id ? ghost : result?.vehicle_id && frame?.vehicles?.find((v) => v.id === result.vehicle_id);
  // Solo se dibujan los vehículos de emergencia (pedido de Conso): los autos de fondo se ven en el color de las calles.
  const specials = useMemo(
    () =>
      [...(frame?.vehicles || []).filter((v) => v.special && !hideVehicleIds?.includes(v.id)), ...(ghost ? [ghost] : [])].sort(
        compareId,
      ),
    [frame, ghost, hideVehicleIds],
  );
  const specialsMove = useMoveTransition(specials.map((v) => v.id));
  const [siren, setSiren] = useState(0);
  const hasSpecials = specials.length > 0;
  useEffect(() => {
    if (!hasSpecials) return undefined;
    const id = setInterval(() => setSiren((s) => 1 - s), SIRENA_MS);
    return () => clearInterval(id);
  }, [hasSpecials]);
  const route = result?.route_coords?.length > 1 ? [result.route_coords] : null;

  // Flota (C1): las que no se dibujan en este mapa (p. ej. la elegida en la mitad base) quedan fuera.
  const fleetItems = useMemo(
    () => (fleet?.items || []).filter((f) => f.status !== 'llego' && !hideVehicleIds?.includes(f.id)),
    [fleet, hideVehicleIds],
  );
  const fleetById = useMemo(() => new globalThis.Map(fleetItems.map((f) => [f.id, f])), [fleetItems]);
  const fleetRoutes = fleetItems.filter((f) => f.route_coords?.length > 1);
  // Etiqueta al lado de cada emergencia en la red ("Amb 1"), con el color de su ruta.
  const fleetLabels = useMemo(
    () =>
      specials
        .map((v) => ({ v, f: fleetById.get(v.id) }))
        .filter((d) => d.f)
        .map(({ v, f }) => ({ id: v.id, position: [v.lon, v.lat], text: f.short, color: f.color })),
    [specials, fleetById],
  );
  const labelsMove = useMoveTransition(fleetLabels.map((d) => d.id));
  const waitingNodes = (fleet?.waiting || []).filter(
    (w) => w.node?.position && !hideVehicleIds?.includes(w.by.id),
  );

  const coverOn = Boolean(coverage?.active && coverage.data);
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
    // La ruta de la emergencia es un glow simple de color sodio (el acento del sitio) DEBAJO de la calle: así el color
    // de ocupación y el flujo de la avenida se siguen viendo encima. Dos capas: halo ancho y núcleo.
    route &&
      new PathLayer({
        id: 'ruta-halo',
        data: route,
        getPath: (p) => p,
        getColor: GLOW_HALO,
        getWidth: 34,
        widthUnits: 'pixels',
        capRounded: true,
        jointRounded: true,
      }),
    route &&
      new PathLayer({
        id: 'ruta-borde',
        data: route,
        getPath: (p) => p,
        getColor: GLOW_NUCLEO,
        getWidth: 19,
        widthUnits: 'pixels',
        capRounded: true,
        jointRounded: true,
      }),
    new PathLayer({
      id: 'calles',
      data: streets,
      getPath: (d) => d.edge.path,
      getColor: (d) => occColor(d.occ?.occupancy ?? 0, 70), // tenue: el flujo de encima es lo que se lee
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
    coverOn &&
      new PathLayer({
        id: 'cobertura',
        data: streets,
        getPath: (d) => d.edge.path,
        getColor: (d) => coverColor(coverage.times.get(d.edge.id), coverage.thresholds, 215),
        getWidth: (d) => d.edge.lanes * 4.5,
        widthUnits: 'meters',
        widthMinPixels: 3,
        widthMaxPixels: 16,
        capRounded: true,
        jointRounded: true,
        extensions: offsetExt,
        getOffset: (d) => (d.edge.twoWay ? 0.6 : 0),
        updateTriggers: { getColor: [coverage?.times, coverage?.thresholds] },
        transitions: { getColor: 400 },
      }),
    // Las rutas de la flota van DEBAJO del flujo: así los vehículos se siguen viendo encima.
    fleetRoutes.length > 0 &&
      new PathLayer({
        id: 'flota-rutas',
        data: fleetRoutes,
        getPath: (f) => f.route_coords,
        getColor: (f) => [...f.color, 130],
        getWidth: 6,
        widthUnits: 'pixels',
        capRounded: true,
        jointRounded: true,
      }),
    new PathLayer({
      id: 'flujo',
      data: comets,
      getPath: (d) => d.path,
      getColor: (d) => d.colors, // un color por vértice: degradé de la cola (transparente) a la cabeza
      getWidth: 3.2,
      widthUnits: 'pixels',
      widthMinPixels: 2,
      capRounded: true,
      jointRounded: true,
      parameters: { depthTest: false },
    }),
    preempted.length > 0 &&
      new ScatterplotLayer({
        id: 'prioridad',
        data: preempted,
        getPosition: (n) => n.position,
        getRadius: 11,
        radiusUnits: 'pixels',
        filled: false,
        stroked: true,
        getLineColor: PASO,
        getLineWidth: 2.5,
        lineWidthUnits: 'pixels',
      }),
    arrived && waitNodes.length > 0 && // dónde esperó: se revela al terminar el trayecto
      new ScatterplotLayer({
        id: 'esperas',
        data: waitNodes,
        getPosition: (w) => w.node.position,
        getRadius: (w) => 8 + Math.sqrt(w.wait_s) * 2.2,
        radiusUnits: 'pixels',
        getFillColor: [...FRENO, 46],
        stroked: true,
        getLineColor: [...FRENO, 220],
        getLineWidth: 2,
        lineWidthUnits: 'pixels',
        pickable: true,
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
    lights.length > 0 &&
      new ScatterplotLayer({
        id: 'luces',
        data: lights,
        getPosition: (l) => l.position,
        getRadius: 4.5,
        radiusUnits: 'pixels',
        getFillColor: (l) => LUZ[l.state],
        stroked: true,
        getLineColor: INK,
        getLineWidth: 1.5,
        lineWidthUnits: 'pixels',
        updateTriggers: { getFillColor: sigById },
      }),
    waitingNodes.length > 0 && // cruces donde una emergencia espera que pase otra con prioridad
      new ScatterplotLayer({
        id: 'en-espera',
        data: waitingNodes,
        getPosition: (w) => w.node.position,
        getRadius: 17,
        radiusUnits: 'pixels',
        getFillColor: [242, 165, 65, 40],
        stroked: true,
        getLineColor: (w) => [...w.by.color, 255],
        getLineWidth: 3,
        lineWidthUnits: 'pixels',
        pickable: true,
      }),
    waitingNodes.length > 0 &&
      new TextLayer({
        id: 'en-espera-texto',
        data: waitingNodes,
        getPosition: (w) => w.node.position,
        getText: (w) =>
          w.holder ? `${w.by.short} espera · ${w.passed ? 'pasó' : 'pasa'} ${w.holder.short}` : `${w.by.short} espera prioridad`,
        getSize: 12,
        getColor: [255, 248, 236, 255],
        getPixelOffset: [0, -28],
        fontFamily: 'Barlow, sans-serif',
        fontWeight: 600,
        characterSet: 'auto',
        background: true,
        getBackgroundColor: [25, 24, 22, 235],
        backgroundPadding: [6, 3],
      }),
    hasSpecials &&
      new ScatterplotLayer({
        id: 'sirena',
        data: specials,
        getPosition: (v) => [v.lon, v.lat],
        getRadius: (v) => (v.id === emergency?.id ? 20 : 16),
        radiusUnits: 'pixels',
        getFillColor: [...SIRENA[siren], 70],
        stroked: true,
        getLineColor: [...SIRENA[siren], 235],
        getLineWidth: 2.5,
        lineWidthUnits: 'pixels',
        updateTriggers: { getFillColor: siren, getLineColor: siren, getRadius: emergency?.id },
        transitions: specialsMove,
      }),
    hasSpecials &&
      new ScatterplotLayer({
        id: 'vehiculos',
        data: specials,
        getPosition: (v) => [v.lon, v.lat],
        getRadius: 6,
        radiusUnits: 'pixels',
        getFillColor: (v) => (fleetById.get(v.id) ? [...fleetById.get(v.id).color, 255] : VEHICLE[v.special] || VEHICLE.ambulancia),
        stroked: true,
        getLineColor: INK,
        getLineWidth: 2,
        lineWidthUnits: 'pixels',
        transitions: specialsMove,
        updateTriggers: { getFillColor: fleetById },
      }),
    fleetLabels.length > 0 &&
      new TextLayer({
        id: 'flota-etiquetas',
        data: fleetLabels,
        getPosition: (d) => d.position,
        getText: (d) => d.text,
        getSize: 12,
        getColor: INK,
        getPixelOffset: [0, 26],
        fontFamily: 'Barlow, sans-serif',
        fontWeight: 700,
        characterSet: 'auto',
        background: true,
        getBackgroundColor: (d) => [...d.color, 245],
        backgroundPadding: [5, 2],
        transitions: labelsMove,
      }),
    markers.length > 0 &&
      new ScatterplotLayer({
        id: 'marcadores',
        data: markers,
        getPosition: (d) => d.position,
        getRadius: 11,
        radiusUnits: 'pixels',
        getFillColor: (d) => (d.label === 'A' ? [237, 232, 224, 255] : [242, 165, 65, 255]),
        stroked: true,
        getLineColor: INK,
        getLineWidth: 2.5,
        lineWidthUnits: 'pixels',
      }),
    markers.length > 0 &&
      new TextLayer({
        id: 'marcadores-texto',
        data: markers,
        getPosition: (d) => d.position,
        getText: (d) => d.label,
        getSize: 13,
        getColor: INK,
        fontFamily: 'Barlow, sans-serif',
        fontWeight: 600,
        characterSet: ['A', 'B'],
      }),
  ].filter(Boolean);

  if (coverOn && coverage.origin) {
    const o = [coverage.origin.lon, coverage.origin.lat];
    layers.push(
      new ScatterplotLayer({
        id: 'cobertura-origen',
        data: [o],
        getPosition: (p) => p,
        getRadius: 9,
        radiusUnits: 'pixels',
        getFillColor: [64, 224, 208, 255],
        stroked: true,
        getLineColor: INK,
        getLineWidth: 3,
        lineWidthUnits: 'pixels',
      }),
      new TextLayer({
        id: 'cobertura-origen-txt',
        data: [o],
        getPosition: (p) => p,
        getText: () => coverage.origin.short,
        getSize: 13,
        getColor: [250, 247, 240, 255],
        getPixelOffset: [0, -20],
        fontWeight: 700,
        outlineWidth: 3,
        outlineColor: INK,
        fontSettings: { sdf: true },
      }),
    );
  }

  // Turno SAMU: el hospital (H) y el lugar de cada llamada en curso.
  if (shiftMarks) {
    const calls = shiftMarks.calls;
    layers.push(
      new ScatterplotLayer({
        id: 'samu-hospital',
        data: [shiftMarks.hospital],
        getPosition: (d) => d.position,
        getRadius: 11,
        radiusUnits: 'pixels',
        getFillColor: [250, 247, 240, 255],
        stroked: true,
        getLineColor: [...FRENO, 255],
        getLineWidth: 3,
        lineWidthUnits: 'pixels',
      }),
      new TextLayer({
        id: 'samu-hospital-h',
        data: [shiftMarks.hospital],
        getPosition: (d) => d.position,
        getText: () => 'H',
        getSize: 14,
        getColor: [...FRENO, 255],
        fontFamily: 'Barlow, sans-serif',
        fontWeight: 800,
      }),
      new TextLayer({
        id: 'samu-hospital-txt',
        data: [shiftMarks.hospital],
        getPosition: (d) => d.position,
        getText: (d) => d.label,
        getSize: 12,
        getColor: [250, 247, 240, 255],
        getPixelOffset: [0, -22],
        fontFamily: 'Barlow, sans-serif',
        fontWeight: 700,
        characterSet: 'auto',
        background: true,
        getBackgroundColor: [25, 24, 22, 235],
        backgroundPadding: [5, 2],
      }),
    );
    if (calls.length)
      layers.push(
        new ScatterplotLayer({
          id: 'samu-llamadas',
          data: calls,
          getPosition: (d) => d.position,
          getRadius: 8,
          radiusUnits: 'pixels',
          getFillColor: (d) => (d.phase === 'en_lugar' ? [...FRENO, 255] : [...FRENO, 150]),
          stroked: true,
          getLineColor: INK,
          getLineWidth: 2,
          lineWidthUnits: 'pixels',
          updateTriggers: { getFillColor: calls.map((c) => c.phase).join() },
        }),
        new TextLayer({
          id: 'samu-llamadas-txt',
          data: calls,
          getPosition: (d) => d.position,
          getText: (d) => `Llamada ${d.n}`,
          getSize: 12,
          getColor: [250, 247, 240, 255],
          getPixelOffset: [0, -20],
          fontFamily: 'Barlow, sans-serif',
          fontWeight: 700,
          characterSet: 'auto',
          background: true,
          getBackgroundColor: [...FRENO, 235],
          backgroundPadding: [5, 2],
        }),
      );
  }

  if (!initialViewState) return <div className="map-empty" />;
  const view = viewState
    ? { viewState, onViewStateChange: ({ viewState: vs }) => onViewStateChange?.(vs) }
    : { initialViewState };

  return (
    <div className="map-frame" onPointerDown={onPointerDown} onClick={onContainerClick} onPointerLeave={clearHover} onWheel={clearHover}>
      <DeckGL
        ref={deckRef}
        {...view}
        controller={controller}
        layers={layers}
        onHover={onHover}
        onDragStart={clearHover}
        onInteractionStateChange={onInteractionStateChange}
        getCursor={getCursor}
      >
        <Map mapStyle={MAP_STYLE} reuseMaps attributionControl={{ compact: true }} />
      </DeckGL>
      {hover && (
        <div
          className="map-tip map-tip--float"
          style={{ left: hover.x + 12, top: hover.y + 12 }}
          dangerouslySetInnerHTML={{ __html: hover.html }}
        />
      )}
    </div>
  );
}
