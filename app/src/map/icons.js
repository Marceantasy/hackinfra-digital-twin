// Íconos de control de cruce dibujados como las señales reales chilenas:
// cabezal de semáforo, PARE octogonal y CEDA EL PASO triangular.
const svg = (w, h, body) =>
  `data:image/svg+xml;charset=utf-8,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${body}</svg>`,
  )}`;

const SIGNAL = svg(
  24,
  48,
  `<rect x="3" y="2" width="18" height="44" rx="5" fill="#1a1917" stroke="#ede8e0" stroke-opacity=".55" stroke-width="2"/>
   <circle cx="12" cy="12" r="4.5" fill="#e0453a"/>
   <circle cx="12" cy="24" r="4.5" fill="#f2a541"/>
   <circle cx="12" cy="36" r="4.5" fill="#4cc38a"/>`,
);

const STOP = svg(
  40,
  40,
  `<polygon points="12,2 28,2 38,12 38,28 28,38 12,38 2,28 2,12" fill="#c8362d" stroke="#f5f1e8" stroke-width="3"/>
   <rect x="11" y="18" width="18" height="4" rx="1" fill="#f5f1e8"/>`,
);

const GIVE_WAY = svg(
  40,
  36,
  `<polygon points="3,3 37,3 20,33" fill="#f5f1e8" stroke="#c8362d" stroke-width="4" stroke-linejoin="round"/>`,
);

// Aviso de semáforo modificado por el motor (prioridad a la emergencia): signo de exclamación azul.
const ALERT = svg(
  24,
  48,
  `<rect x="3" y="2" width="18" height="44" rx="9" fill="#1d5fff" stroke="#f5f1e8" stroke-width="2"/>
   <rect x="9.5" y="8" width="5" height="22" rx="2.5" fill="#f5f1e8"/>
   <circle cx="12" cy="37.5" r="3.2" fill="#f5f1e8"/>`,
);
export const ALERT_ICON = { id: 'alerta', url: ALERT, width: 24, height: 48 };

export const CONTROL_ICONS = {
  signal: { id: 'signal', url: SIGNAL, width: 24, height: 48, size: 22 },
  stop: { id: 'stop', url: STOP, width: 40, height: 40, size: 14 },
  give_way: { id: 'give_way', url: GIVE_WAY, width: 40, height: 36, size: 13 },
};

export const CONTROL_LABEL = {
  signal: 'Semáforo',
  stop: 'Pare',
  give_way: 'Ceda el paso',
  none: 'Sin control',
};
