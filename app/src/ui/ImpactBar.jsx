// Franja fija con el impacto de la sesión (F4): tiempo devuelto a las emergencias y su equivalente en supervivencia.
// Fuente del 7–10 % por minuto en un paro cardiorrespiratorio: research/problema.md.
import { mmss } from './format.js';

const PER_MIN = [7, 10];

export default function ImpactBar({ impact }) {
  if (!impact.n) return null;
  const avg = impact.saved / impact.n;
  const neg = impact.saved < 0;
  const [lo, hi] = PER_MIN.map((k) => Math.max(0, (avg / 60) * k));
  return (
    <aside className={`impactbar${neg ? ' impactbar--neg' : ''}`} aria-label="Impacto de la sesión">
      <div className="impactbar__main">
        <span className="impactbar__label">{neg ? 'Tiempo perdido' : 'Tiempo devuelto a emergencias'}</span>
        <span className="impactbar__value num">{mmss(Math.abs(impact.saved))}</span>
        <span className="impactbar__sub">
          en {impact.n} despacho{impact.n === 1 ? '' : 's'} · {neg ? '' : '−'}
          {Math.abs(Math.round(avg))} s promedio{impact.worse ? ` · ${impact.worse} empeoró` : ''}
        </span>
      </div>
      {!neg && hi >= 0.5 && (
        <p className="impactbar__note" title="Supervivencia en paro cardiorrespiratorio: −7 a −10 % por minuto sin atención (research/problema.md)">
          ≈ +{lo.toFixed(0)}–{hi.toFixed(0)} % de supervivencia por despacho en un paro cardíaco
        </p>
      )}
      <button type="button" className="impactbar__reset" onClick={impact.reset} aria-label="Reiniciar el contador">
        ↺
      </button>
    </aside>
  );
}
