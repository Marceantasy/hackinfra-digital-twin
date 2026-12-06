import { ALL_STRATEGIES } from '../data/useTrip.js';
import { nodeLabel } from '../data/network.js';
import { STATUS_LABEL, css } from '../data/fleet.js';
import { mmss } from './format.js';

// Emergencias en la red (C1): cada una con su color, su estado y su hora estimada de llegada. Si dos
// se cruzan, la que espera dice en qué cruce y quién pasa primero.

const TONE = {
  'con-prioridad': 'paso',
  esperando: 'sodio',
  'en-fila': 'freno',
  'en-rojo': 'freno',
  llego: 'paso',
};

function detail(f) {
  const where = f.node ? nodeLabel(f.node) : null;
  if (f.status === 'esperando') {
    if (!f.holder) return `En ${where}: el cruce tiene la prioridad dada a otro acceso.`;
    return f.passed
      ? `En ${where}: pasó primero ${f.holder.label}, que llegaba antes al cruce. Ahora le toca, pero el semáforo todavía no le da el verde.`
      : `En ${where}: pasa primero ${f.holder.label}, que llega antes al cruce. Le toca cuando el cruce quede libre.`;
  }
  if (f.status === 'con-prioridad') return `Verde a su favor en ${where}.`;
  if (f.status === 'en-fila') return `En la fila antes de ${where}.`;
  if (f.status === 'en-rojo') return `Esperando el verde en ${where}.`;
  return null;
}

function eta(f) {
  if (f.status === 'llego') return null;
  if (f.eta_s >= 0) return `llega en ${mmss(f.eta_s)}`;
  return `+${mmss(-f.eta_s)} sobre lo estimado`;
}

export default function Fleet({ fleet }) {
  const items = fleet?.items || [];
  if (!items.length) return null;
  return (
    <section className="block" aria-labelledby="fleet-h">
      <h2 id="fleet-h" className="label">
        Emergencias en la red <span className="num">· {items.filter((f) => f.status !== 'llego').length}</span>
      </h2>
      <ol className="fleet">
        {items.map((f) => {
          const d = detail(f);
          return (
            <li key={f.id} className="fleet__item" style={{ '--c': css(f.color) }}>
              <span className="fleet__swatch" aria-hidden="true" />
              <div className="fleet__main">
                <p className="fleet__name">
                  {f.label}
                  <span className="fleet__strat">{ALL_STRATEGIES.find((s) => s.value === f.strategy)?.short ?? f.strategy}</span>
                </p>
                {d && <p className="fleet__detail">{d}</p>}
              </div>
              <div className="fleet__side">
                <span className={`pill pill--${TONE[f.status] || 'neutro'}`}>{STATUS_LABEL[f.status]}</span>
                {eta(f) && <span className="fleet__eta num">{eta(f)}</span>}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
