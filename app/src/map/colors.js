// Escala de ocupación (pedido de Conso): blanco (0 %) → amarillo (40 %) → rojo (80 % o más).
export const OCC_STOPS = [
  [0.0, [255, 255, 255]], // blanco: calle libre
  [0.4, [255, 214, 0]], // amarillo: fluye cargada
  [0.8, [230, 30, 30]], // rojo: saturada (y todo lo que pase de 80 %)
];

export const SATURATED = 0.8; // SUPUESTO: desde aquí un arco cuenta como "saturado" (= rojo puro)

// Color de una ocupación intermedia por centro de masa: entre los dos colores vecinos x0 < x < x1, cada uno
// pesa más cuanto más cerca está:  w0 = (x1 - x) / (x1 - x0),  w1 = (x - x0) / (x1 - x0)
// y el color es  (w0·c0 + w1·c1) / (w0 + w1).  En 20 % hereda mitad blanco y mitad amarillo; en 70 %,
// 25 % amarillo y 75 % rojo. Bajo 0 % es blanco y sobre 80 % es rojo.
export function occColor(o, alpha = 255) {
  const x = Math.max(0, Math.min(1, Number.isFinite(o) ? o : 0));
  const last = OCC_STOPS[OCC_STOPS.length - 1];
  if (x >= last[0]) return [...last[1], alpha];
  let i = 1;
  while (x > OCC_STOPS[i][0]) i++;
  const [x0, c0] = OCC_STOPS[i - 1];
  const [x1, c1] = OCC_STOPS[i];
  const w0 = (x1 - x) / (x1 - x0);
  const w1 = (x - x0) / (x1 - x0);
  const mix = (k) => (w0 * c0[k] + w1 * c1[k]) / (w0 + w1);
  return [mix(0), mix(1), mix(2), alpha];
}

export function occCss(o) {
  const [r, g, b] = occColor(o);
  return `rgb(${r | 0} ${g | 0} ${b | 0})`;
}

export const OCC_GRADIENT = `linear-gradient(90deg, ${OCC_STOPS.map(([x, [r, g, b]]) => `rgb(${r} ${g} ${b}) ${x * 100}%`).join(', ')}, rgb(${OCC_STOPS.at(-1)[1].join(' ')}) 100%)`;

export const VEHICLE = {
  fondo: [237, 232, 224, 170],
  ambulancia: [245, 241, 232, 255],
  bomberos: [224, 69, 58, 255],
};
