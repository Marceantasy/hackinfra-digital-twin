"""Precalienta la caché del agente (`outputs/agent_cache/`) con los viajes de la demo.

La caché del agente se indexa por lo que el agente VE (ocupación, filas, ETA...), así que solo sirve si el viaje
parte del MISMO estado de tráfico. Este script lo hace reproducible: reinicia la simulación con los parámetros
dados, la pausa de inmediato y mide los viajes con `agente_ruteo` (sin inyectarlos). Cada viaje informa cuánto tardó
y cuántas decisiones salieron de la caché; una segunda corrida debe tardar segundos (`--repetir 2` lo comprueba).

Usa la MISMA red que la demo (la clave de la caché incluye lo que el agente ve en esa red).

Uso (con la API arriba y `VELUM_API_KEY` en `.env`):
    python scripts/precalentar_agente.py [--api http://localhost:8000] [--demanda 1.0] [--repetir 2]

Los viajes son los de los escenarios de un clic (`app/src/data/scenarios.js`, recorte de Irarrázaval). Puntos [lat, lon].
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request

# [lat, lon], los mismos puntos que app/src/data/scenarios.js (que los da como [lon, lat])
P = {
    "camposDeportes": (-33.45375, -70.60895),
    "irarrazavalOeste": (-33.453948, -70.607379),
    "suecia": (-33.45470, -70.59985),
    "alvaroPuga": (-33.45198, -70.60506),
    "dubleAlmeyda": (-33.45564, -70.60519),
    "segundaCia": (-33.45264, -70.60892),
}
VIAJES = [
    ("ambulancia", "irarrazavalOeste", "suecia"),
    ("ambulancia", "alvaroPuga", "dubleAlmeyda"),
    ("ambulancia", "camposDeportes", "suecia"),
    ("bomberos", "segundaCia", "suecia"),
]


def post(api: str, path: str, body: dict, timeout: float = 1800) -> dict:
    req = urllib.request.Request(api + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def corrida(api: str, demanda: float, periodo: str, semilla: int, estrategia: str) -> list[dict]:
    post(api, "/sim/start", {"demand_mult": demanda, "period": periodo, "seed": semilla})
    post(api, "/sim/control", {"action": "pause", "speed": 1})  # estado fijo: todos los viajes parten del mismo
    filas = []
    for tipo, a, b in VIAJES:
        t0 = time.time()
        r = post(api, "/trip", {"vehicle_type": tipo, "origin": P[a], "dest": P[b], "strategy": estrategia,
                                 "inject": False})
        filas.append({"viaje": f"{tipo} {a}→{b}", "s": round(time.time() - t0, 1), "delay_s": r["delay_s"],
                      "controller": r.get("controller")})
    return filas


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--api", default="http://localhost:8000")
    ap.add_argument("--demanda", type=float, default=1.0)
    ap.add_argument("--periodo", default="punta", choices=["punta", "valle"])
    ap.add_argument("--semilla", type=int, default=42)
    ap.add_argument("--estrategia", default="agente_ruteo", choices=["agente_ruteo", "anticipada_ruteo"])
    ap.add_argument("--repetir", type=int, default=2, help="corridas; la 2.ª debe salir casi toda de la caché")
    a = ap.parse_args()
    for n in range(1, a.repetir + 1):
        print(f"\n== Corrida {n}/{a.repetir} (demanda {a.demanda}, {a.periodo}, semilla {a.semilla}) ==")
        for f in corrida(a.api, a.demanda, a.periodo, a.semilla, a.estrategia):
            c = f["controller"] or {}
            extra = f"decisiones {c.get('decisions')}, errores {c.get('errors')}" if c.get("kind") == "agente" else c.get("kind")
            aviso = f"  ⚠ {c['fallback']}" if c.get("fallback") else ""
            print(f"  {f['viaje']:<42} {f['s']:>7} s  demora {f['delay_s']:>6} s  ({extra}){aviso}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
