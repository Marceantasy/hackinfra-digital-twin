// Escenarios de casos borde con un clic (C2). Cada uno despacha una o más emergencias en vivo, con
// los puntos del recorte de Irarrázaval (data/demo) y las bases reales de research/bases-emergencia.md.
// Los puntos son [lon, lat]; el viaje parte y termina en el cruce más cercano a cada uno.
import { useCallback, useRef, useState } from 'react';

const P = {
  camposDeportes: [-70.60895, -33.45375], // Irarrázaval / Campos de Deportes (extremo poniente)
  // Irarrázaval al oriente, 230 m antes de Pedro de Valdivia (nodo n4713965980): entra al cruce por Irarrázaval
  // en ~16 s a flujo libre. (Desde Marchant Pereira el ruteo sube y llega por Pedro de Valdivia: no se cruzaban.)
  irarrazavalOeste: [-70.607379, -33.453948],
  suecia: [-70.59985, -33.45470], // Irarrázaval / Suecia (extremo oriente)
  alvaroPuga: [-70.60506, -33.45198], // Pedro de Valdivia / Álvaro Puga (norte del cruce)
  dubleAlmeyda: [-70.60519, -33.45564], // Pedro de Valdivia / Dublé Almeyda (sur del cruce)
  segundaCia: [-70.60892, -33.45264], // 2.ª Cía. Bomberos de Ñuñoa, Av. Antonio Varas 2778 (OSM)
  // Extremos de los trayectos de sim/anticipada_casos.py (los nombres de research/anticipada-casos.md), en [lon, lat].
  irarrazavalOesteExtremo: [-70.61247, -33.45326], // Irarrázaval, extremo oeste
  irarrazavalEsteExtremo: [-70.59639, -33.45504], // Irarrázaval, extremo este
  aleatorio1Origen: [-70.59741, -33.44933], // trayecto "aleatorio 1" (2,7 km), norte-este → sur-oeste
  aleatorio1Destino: [-70.61172, -33.45766],
  aleatorio2Origen: [-70.61113, -33.45222], // trayecto "aleatorio 2" (1,5 km), norte-oeste → sur-este
  aleatorio2Destino: [-70.60573, -33.45888],
};

// wait: segundos simulados que se esperan antes de despachar ese paso (desde el paso anterior).
export const SCENARIOS = [
  {
    id: 'cruce',
    title: 'Dos ambulancias se cruzan',
    where: 'Irarrázaval / Pedro de Valdivia',
    story:
      'La de Pedro de Valdivia sale 2 s antes que la de Irarrázaval y las dos llegan al cruce casi al mismo tiempo. Pasa primero la que llega antes, aunque la otra pida el verde en medio, y la segunda espera su turno.',
    // La de Pedro de Valdivia tarda ~18 s al cruce a flujo libre (más si hay fila en su acceso) y la de Irarrázaval ~16 s.
    // Medido con la simulación en marcha (0-330 s de calentamiento, 8 estados de tráfico), con la de Pedro de Valdivia saliendo
    // 2 s antes: en 7 de 8 la de Irarrázaval termina esperándola (+5 a +14 s de demora; sin conflicto serían 1-3 s) y en el
    // octavo se invierte el orden. Antes salían a la par y la de Pedro de Valdivia llegaba hasta 14 s tarde por su fila.
    steps: [
      { vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.alvaroPuga, to: P.dubleAlmeyda },
      { wait: 2, vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.irarrazavalOeste, to: P.suecia },
    ],
  },
  {
    id: 'detras',
    title: 'Ambulancia 20 s detrás de otra',
    where: 'Irarrázaval, al oriente',
    story:
      'Dos ambulancias por la misma ruta, la segunda sale 20 s después. Cada semáforo tiene que volver a darle el verde a la de atrás cuando le toca, sin que alcance a la de adelante.',
    steps: [
      { vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.camposDeportes, to: P.suecia },
      { wait: 20, vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.camposDeportes, to: P.suecia },
    ],
  },
  {
    id: 'bomberos',
    title: 'Bomberos de la 2.ª Cía. → oriente',
    where: 'Antonio Varas 2778 → Irarrázaval / Suecia',
    story:
      'La 2.ª Compañía de Bomberos de Ñuñoa está a una cuadra de Irarrázaval: cada rojo en su salida es tiempo perdido. Se compara el mismo viaje sin prioridad y con el verde anticipado inteligente.',
    steps: [
      { vehicleType: 'bomberos', strategy: 'vaciado_adaptativo', from: P.segundaCia, to: P.suecia, compare: true, select: true },
    ],
  },
  // Casos de la propuesta `vaciado_adaptativo` (decisión 0029). El front compara contra la referencia `base_rojo` (GPS con tráfico que
  // cruza en rojo, decisión 0028). `demand` reinicia la simulación con ese multiplicador. Medido en la API el 6 dic con la semilla 42, tiempo
  // total (referencia → propuesta): control 179 → 108 s; filas 244 → 205 s; atrapada 138 → 187 s (PEOR con esta semilla; con las semillas 1-3
  // gana: 138 → 110 s). Un viaje por botón, elegidos por mostrar el efecto; la media está en docs/cifras.md.
  {
    id: 'ant-control',
    title: 'Verde anticipado · avenida sin fila',
    where: 'Irarrázaval, de oriente a poniente · demanda 55 %',
    demand: 0.55,
    story:
      'Punta observada y la avenida casi libre. El GPS con tráfico toma un rodeo (179 s); la propuesta va por la ruta más corta y adelanta el verde (108 s). Sin fila no hay mucho que vaciar: la ganancia viene sobre todo de la ruta corta. Con otras semillas el ahorro va de 24 a 76 s.',
    steps: [
      { vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.irarrazavalEsteExtremo, to: P.irarrazavalOesteExtremo, compare: true, select: true },
    ],
  },
  {
    id: 'ant-filas',
    title: 'Verde anticipado · filas en la ruta',
    where: 'Trayecto de 2,7 km · demanda 100 %',
    demand: 1.0,
    story:
      'Un viaje largo cruza varios semáforos con fila. La propuesta va por la ruta más corta y cada semáforo empieza a vaciar su fila justo antes de que llegue la ambulancia. Se compara contra un GPS con tráfico que cruza en rojo (244 s contra 205 s).',
    steps: [
      { vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.aleatorio1Origen, to: P.aleatorio1Destino, compare: true, select: true },
    ],
  },
  {
    id: 'ant-atrapada',
    title: 'Verde anticipado · ambulancia atrapada',
    where: 'Trayecto de 1,5 km · demanda 150 %',
    demand: 1.5,
    story:
      'Con 150 % de demanda las calles están llenas. La propuesta adelanta el verde para vaciar las filas de la ruta. Ojo: con la semilla de este botón llega peor que el GPS (187 s contra 138 s); con otras semillas gana unos 28 s, y en 36 viajes a 150 % promedia −28,8 s con 4 peores.',
    steps: [
      { vehicleType: 'ambulancia', strategy: 'vaciado_adaptativo', from: P.aleatorio2Origen, to: P.aleatorio2Destino, compare: true, select: true },
    ],
  },
];

// Ejecuta un escenario: limpia el viaje mostrado, pone la simulación en marcha y despacha cada paso a su hora.
export function useScenarios(sim, trip) {
  const [active, setActive] = useState(null); // escenario en pantalla (el aviso con su historia)
  const [running, setRunning] = useState(false);
  const frameT = useRef(0);
  frameT.current = sim.frame?.t ?? 0;
  const runId = useRef(0);

  const waitSim = (s, id) =>
    new Promise((resolve) => {
      const t0 = frameT.current;
      const tick = setInterval(() => {
        if (runId.current !== id || frameT.current - t0 >= s || frameT.current < t0) {
          clearInterval(tick);
          resolve();
        }
      }, 100);
    });

  const run = useCallback(
    async (sc) => {
      const id = ++runId.current;
      trip.clear();
      setActive(sc);
      // Los casos de la anticipada fijan la demanda y la punta: siempre se reinicia (semilla 42), para que el tráfico sea
      // el mismo de las cifras de arriba aunque la demo ya estuviera en esa demanda.
      if (sc.demand != null) {
        await sim.restart({ demand_mult: sc.demand, period: 'punta' });
        if (runId.current !== id) return;
      }
      setRunning(true);
      // together: todas parten en el mismo instante simulado (se despachan con la simulación en pausa).
      await sim.setPlaying(!sc.together);
      for (const step of sc.steps) {
        if (step.wait) await waitSim(step.wait, id);
        if (runId.current !== id) return;
        const r = await trip.launch(step);
        if (!r) break; // el error queda en el despacho
      }
      if (sc.together && runId.current === id) await sim.setPlaying(true);
      if (runId.current === id) setRunning(false);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [sim.playing, sim.setPlaying, sim.restart, trip.clear, trip.launch],
  );

  const dismiss = useCallback(() => {
    runId.current++;
    setActive(null);
    setRunning(false);
  }, []);

  return { run, running, active, dismiss };
}
