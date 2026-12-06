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
      { vehicleType: 'ambulancia', strategy: 'anticipada_ruteo', from: P.alvaroPuga, to: P.dubleAlmeyda },
      { wait: 2, vehicleType: 'ambulancia', strategy: 'anticipada_ruteo', from: P.irarrazavalOeste, to: P.suecia },
    ],
  },
  {
    id: 'detras',
    title: 'Ambulancia 20 s detrás de otra',
    where: 'Irarrázaval, al oriente',
    story:
      'Dos ambulancias por la misma ruta, la segunda sale 20 s después. Cada semáforo tiene que volver a darle el verde a la de atrás cuando le toca, sin que alcance a la de adelante.',
    steps: [
      { vehicleType: 'ambulancia', strategy: 'anticipada_ruteo', from: P.camposDeportes, to: P.suecia },
      { wait: 20, vehicleType: 'ambulancia', strategy: 'anticipada_ruteo', from: P.camposDeportes, to: P.suecia },
    ],
  },
  {
    id: 'bomberos',
    title: 'Bomberos de la 2.ª Cía. → oriente',
    where: 'Antonio Varas 2778 → Irarrázaval / Suecia',
    story:
      'La 2.ª Compañía de Bomberos de Ñuñoa está a una cuadra de Irarrázaval: cada rojo en su salida es tiempo perdido. Se compara el mismo viaje sin prioridad y con el verde anticipado inteligente.',
    steps: [
      { vehicleType: 'bomberos', strategy: 'anticipada_ruteo', from: P.segundaCia, to: P.suecia, compare: true, select: true },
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
    [sim.playing, sim.setPlaying, trip.clear, trip.launch],
  );

  const dismiss = useCallback(() => {
    runId.current++;
    setActive(null);
    setRunning(false);
  }, []);

  return { run, running, active, dismiss };
}
