"""Casos de prueba que muestran qué aporta la `anticipada` frente a la prioridad sola (decisiones 0012 y 0017).

Todos corren sobre la red real de Irarrázaval con el MISMO estado de tráfico para cada política (decisión 0010) y la
ruta fija (estrategias `prioridad` y `anticipada`, sin `ruteo`), de modo que la única diferencia es el verde anticipado.
Cada caso es un escenario de demanda más un trayecto:

| caso | qué muestra | escenario | trayecto |
|---|---|---|---|
| `control` | sin fila no empeora: empata con la prioridad | `calibrado` | `Irarrázaval O→P` |
| `fila_ruta` | fila en la ruta: ahorra demora | `general125` | `Irarrázaval P→O` |
| `congestion` | ambulancia que casi no llega con la prioridad sola | `general150` | `aleatorio 1` |
| `vaciado` | el vaciado de salidas llenas suma sobre el verde de la ruta | `general150` | `Irarrázaval P→O` (sem. 6), `aleatorio 1` (sem. 4) |

El caso `vaciado` se eligió DESPUÉS de mirar el barrido completo (en el resto el vaciado no cambia nada): es una
selección, no un promedio.

Con ruteo libre (`ruteo_prioridad` contra `anticipada_ruteo`, la ambulancia puede esquivar las filas):

| caso | qué muestra | escenario | trayecto |
|---|---|---|---|
| `ruteo_rescata` | aun esquivando filas, el verde anticipado la saca de atascos que la ruta con colas no evita | `general125` sem. 4 y `general150` sem. 7 | `aleatorio 1` |
| `sin_palanca` | un atasco que la `anticipada` no resuelve: la espera es en un cruce sin semáforo (la ruta directa lo evita) | `general150` sem. 4 | `Irarrázaval P→O` |

`sin_palanca` es un límite, no un beneficio: se deja a propósito para no prometer más de lo que hace la `anticipada`.

`solo_ruta` es la `anticipada` sin vaciar calles de salida: la diferencia con `anticipada` es lo que aporta el vaciado.

Uso:
    python -m sim.anticipada_casos --csv research/anticipada-casos.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from sim.agent import Controller, follow_recommendation
from sim.dose_sweep import SCENARIOS, build
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT
from sim.sweep import default_trips

T0 = 1200.0  # SUPUESTO: se mide a los 1200 s de la punta, como en agent_compare


def solo_ruta(signals: list[dict], recommended: set[str]) -> set[str]:
    """La `anticipada` sin vaciar calles de salida: aísla el aporte del verde anticipado en la ruta."""
    return {s["node"] for s in signals if s["tipo"] == "ruta" and s["node"] in recommended}


POLICIES = {"prioridad": None, "solo_ruta": solo_ruta, "anticipada": follow_recommendation}
POLICIES_RUTEO = {"ruteo_prioridad": None, "anticipada_ruteo": follow_recommendation}  # ruta con colas: puede esquivar filas
TRIP_NAMES = {0: "Irarrázaval O→P", 1: "Irarrázaval P→O", 2: "aleatorio 1"}  # se comprueba al correr: si cambian los trayectos, falla
CASES = {  # nombre -> [(escenario, semilla, índice de trayecto)]
    "control": [("calibrado", sd, 0) for sd in (4, 5, 6)],
    "fila_ruta": [("general125", sd, 1) for sd in (4, 5, 6)],
    "congestion": [("general150", sd, 2) for sd in (4, 5, 6)],
    "vaciado": [("general150", 6, 1), ("general150", 4, 2)],
    "ruteo_rescata": [("general125", 4, 2), ("general150", 7, 2)],
    "sin_palanca": [("general150", 4, 1)],
}
FREE_ROUTE = {"ruteo_rescata", "sin_palanca"}  # casos con ruteo libre en ambas políticas
COLS = ("delay_s", "stops", "arrived", "cross_queue_mean", "cross_queue_max", "bg_total_delay_s")


def run_case(case: str, data: Path = ROOT / "data", only: tuple[tuple[str, int, int], ...] | None = None) -> list[dict]:
    """Una fila por (escenario, semilla, trayecto, política). `only` limita a algunos de los casos del grupo."""
    rows = []
    for scenario, seed, t in only or CASES[case]:
        sim, net, router = build(data, scenario, seed, T0 + 3600)
        sim.run(T0)
        name, o, d = default_trips(net, router)[t]
        assert name == TRIP_NAMES[t], f"el trayecto {t} ahora es {name!r}: revisar los casos"
        corridor = corridor_of(net, router.route(o, d))
        for pol, fn in (POLICIES_RUTEO if case in FREE_ROUTE else POLICIES).items():
            strategy = pol if case in FREE_ROUTE else "prioridad"
            m = measure_strategy(sim, net, router, corridor, o, d, strategy, controller=Controller(fn) if fn else None)
            rows.append({"case": case, "scenario": scenario, "seed": seed, "trip": name, "policy": pol,
                         **{c: m[c] for c in COLS}})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", default=list(CASES), choices=list(CASES))
    ap.add_argument("--csv", default=str(ROOT / "research" / "anticipada-casos.csv"))
    a = ap.parse_args()
    rows = [r for c in a.cases for r in run_case(c)]
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["case"], r["seed"], r["trip"], r["policy"], r["delay_s"] if r["arrived"] else "NO LLEGA", r["stops"], r["cross_queue_max"])


if __name__ == "__main__":
    main()
