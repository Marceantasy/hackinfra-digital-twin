// Escala de ocupación: tiza (calle libre) → sodio (fluye cargada) → freno (saturada).
// Mismos valores que los tokens --tiza / --sodio / --freno de theme.css.
export const OCC_STOPS = [
  [0.0, [112, 106, 98]], // asfalto claro: calle casi vacía, se retira al fondo
  [0.35, [226, 216, 196]], // tiza
  [0.7, [242, 165, 65]], // sodio
  [1.0, [224, 69, 58]], // freno
];

export const SATURATED = 0.85; // SUPUESTO: umbral para contar un arco como "saturado"

export function occColor(o, alpha = 255) {
  const x = Math.max(0, Math.min(1, Number.isFinite(o) ? o : 0));
  for (let i = 1; i < OCC_STOPS.length; i++) {
    const [x1, c1] = OCC_STOPS[i];
    if (x <= x1) {
      const [x0, c0] = OCC_STOPS[i - 1];
      const r = (x - x0) / (x1 - x0);
      return [c0[0] + (c1[0] - c0[0]) * r, c0[1] + (c1[1] - c0[1]) * r, c0[2] + (c1[2] - c0[2]) * r, alpha];
    }
  }
  return [...OCC_STOPS[OCC_STOPS.length - 1][1], alpha];
}

export function occCss(o) {
  const [r, g, b] = occColor(o);
  return `rgb(${r | 0} ${g | 0} ${b | 0})`;
}

export const OCC_GRADIENT = `linear-gradient(90deg, ${OCC_STOPS.map(([x, [r, g, b]]) => `rgb(${r} ${g} ${b}) ${x * 100}%`).join(', ')})`;

export const VEHICLE = {
  fondo: [237, 232, 224, 170],
  ambulancia: [245, 241, 232, 255],
  bomberos: [224, 69, 58, 255],
};
