"""Agente que regula los semáforos para despejar el paso a la emergencia (experimento).

Cada `INTERVAL_S` segundos simulados el controlador arma una observación de los próximos `HORIZON` semáforos de la
ruta y de las calles de salida que hay que vaciar aguas abajo, le suma la recomendación de un algoritmo (`recommend`)
y la entrega a una política, que responde cuáles ponen verde por adelantado. La prioridad al llegar la emergencia (decisión 0012) sigue siempre activa:
el agente solo decide lo que pasa ANTES.

Los límites se aplican aquí y no dependen del modelo: solo los semáforos observados, verde
anticipado con duración máxima y descanso posterior, y nunca se le quita el verde al acceso donde va la emergencia.

El reloj simulado se detiene mientras el agente piensa (SUPUESTO: decisión instantánea).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from sim.engine import PREEMPT_CLEAR_S, Simulation

ROOT = Path(__file__).resolve().parent.parent
INTERVAL_S = 10.0  # SUPUESTO: cada cuánto decide
HORIZON = 6  # SUPUESTO: semáforos de la ruta que ve por delante
MAX_ADVANCE_S = 90.0  # SUPUESTO: duración máxima de un verde anticipado
COOLDOWN_S = 60.0  # SUPUESTO: descanso antes de volver a adelantar el verde en ese cruce
MARGIN_S = 15.0  # SUPUESTO: holgura de la recomendación algorítmica
DRAIN_SHOW = 0.5  # SUPUESTO: ocupación desde la que una calle de salida se muestra como candidata a vaciar
DRAIN_GREEN = 0.8  # SUPUESTO: ocupación desde la que el algoritmo recomienda vaciarla
MAX_DRAINS = 4  # SUPUESTO

VELUM_URL = "https://inkling.velum.sh/v1/chat/completions"
DEFAULT_MODEL = "inkling-2-mini"

SYSTEM = """Controlas semáforos para que un vehículo de emergencia pase por una ciudad congestionada sin detenerse.
Cada 10 s recibes semáforos candidatos y la recomendación de un algoritmo. Hay dos tipos:
- "ruta": semáforo en la ruta de la emergencia. "verde" deja en verde SOLO el acceso por donde ella vendrá, hasta que cruce.
  Al llegar la emergencia a ese acceso el verde se da solo: decides cuánto antes darlo para que la fila de adelante se vaya.
- "salida": semáforo aguas abajo, fuera de la ruta, al final de una calle llena donde quieren entrar autos que van delante de la
  emergencia (y que por eso no avanzan). "verde" vacía esa calle.
Un verde forzado deja en rojo los demás accesos del cruce, dura máximo 90 s y luego hay 60 s sin poder repetir.
Cada auto en una fila tarda `headway_s` en salir, más 4 s de despeje. Si la salida de un semáforo de ruta está llena
(salida_ocupacion cerca de 1), su fila no puede irse hasta vaciar primero más adelante. Adelantar demasiado detiene sin necesidad
a las calles transversales; adelantar tarde deja a la emergencia atrapada.
Prioridad: 1) minimizar la demora de la emergencia; 2) no castigar de más al resto.
La recomendación es una sugerencia: apártate de ella cuando veas una razón.
Responde solo JSON: {"verde": ["S2"], "normal": ["S3"], "razon": "una frase"}. Un semáforo que no menciones sigue la recomendación."""


def signals_ahead(sim: Simulation, vid: str, horizon: int = HORIZON) -> list[dict]:
    """Próximos semáforos de la ruta, sin el del acceso donde ya va la emergencia (ese lo maneja la prioridad)."""
    veh = sim.vehicles[vid]
    out, eta = [], 0.0
    for i in range(veh.idx, len(veh.route) - 1):
        edge = sim.edges[veh.route[i]]
        left = edge.free_time_s
        if i == veh.idx and veh.t_enter is not None:
            left = max(0.0, left - (sim.t - veh.t_edge_enter))
        eta += left
        node = edge.v
        if node not in sim.signals or i == veh.idx:
            continue
        nxt = sim.edges[veh.route[i + 1]]
        pre = sim.preempt.get(node)
        out.append({
            "tipo": "ruta", "node": node, "edge": edge.id, "next": nxt.id,
            "eta_libre_s": round(eta),
            "fila_ruta": len(edge.queue), "capacidad_ruta": edge.storage, "headway_s": round(edge.headway_s, 1),
            "despeje_estimado_s": round(PREEMPT_CLEAR_S + len(edge.queue) * edge.headway_s),
            "fila_transversal": sum(len(sim.edges[e].queue) for e in sim._incoming.get(node, []) if e != edge.id),
            "salida_ocupacion": round(nxt.count / nxt.storage, 2),
            "verde_ahora": sim.signals[node].allows((edge.id, nxt.id), sim.t),
            "verde_forzado": bool(pre and pre[0] == edge.id and pre[2] == vid),
        })
        if len(out) == horizon:
            break
    return out


def drains_ahead(sim: Simulation, vid: str, signals: list[dict]) -> list[dict]:
    """Calles de salida (fuera de la ruta, con semáforo al final) llenas y a las que quieren entrar autos que van
    delante de la emergencia: como la fila es FIFO, mientras no se vacíen, la fila de la ruta no avanza."""
    veh = sim.vehicles[vid]
    on_route = {sim.edges[e].v for e in veh.route} | {sim.edges[veh.route[0]].u}
    ahead = {veh.route[veh.idx]: 0}  # arco de la ruta -> eta de la emergencia al final
    ahead.update({s["edge"]: s["eta_libre_s"] for s in signals})
    found: dict[str, dict] = {}
    for eid, eta in ahead.items():
        for other in sim.edges[eid].queue:
            car = sim.vehicles[other]
            if other == vid or car.idx >= len(car.route) - 1:
                continue
            out = sim.edges[car.route[car.idx + 1]]
            node = out.v
            if out.id in veh.route or node in on_route or node not in sim.signals:
                continue
            occupancy = out.count / out.storage
            following = sorted(e.id for e in sim.edges.values() if e.u == node and e.v != out.u)
            if occupancy < DRAIN_SHOW or not following:
                continue
            head = sim.vehicles[out.queue[0]] if out.queue else None
            nxt = head.route[head.idx + 1] if head else following[0]
            cand = found.get(node)
            if cand is None:
                pre = sim.preempt.get(node)
                cand = found[node] = {
                    "tipo": "salida", "node": node, "edge": out.id, "next": nxt,
                    "eta_libre_s": eta, "salida_ocupacion": round(occupancy, 2), "autos_de_la_ruta_que_van_ahi": 0,
                    "fila": len(out.queue), "headway_s": round(out.headway_s, 1),
                    "despeje_estimado_s": round(PREEMPT_CLEAR_S + len(out.queue) * out.headway_s),
                    "fila_transversal": sum(len(sim.edges[e].queue) for e in sim._incoming.get(node, []) if e != out.id),
                    "verde_forzado": bool(pre and pre[0] == out.id and pre[2] == vid),
                }
            if cand["edge"] == out.id:
                cand["autos_de_la_ruta_que_van_ahi"] += 1
    return sorted(found.values(), key=lambda c: (-c["salida_ocupacion"], c["eta_libre_s"], c["node"]))[:MAX_DRAINS]


def recommend(signals: list[dict]) -> set[str]:
    """Algoritmo `anticipada`. En la ruta: adelantar el verde cuando la fila tarda en salir casi lo mismo que la
    emergencia en llegar. En las salidas: vaciar las que están casi llenas."""
    return {s["node"] for s in signals
            if (s["salida_ocupacion"] >= DRAIN_GREEN if s["tipo"] == "salida"
                else s["fila_ruta"] and s["eta_libre_s"] <= s["despeje_estimado_s"] + MARGIN_S)}


def follow_recommendation(signals: list[dict], recommended: set[str]) -> set[str]:
    return recommended


class VelumPolicy:
    """Pide la decisión a Velum Labs (Inkling 2 Mini). Respuestas en caché para reproducir; ante un error se sigue la recomendación."""

    def __init__(self, model: str | None = None, cache_dir: Path = ROOT / "outputs" / "agent_cache",
                 log: Path | None = ROOT / "outputs" / "agent_log.jsonl") -> None:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
        self.key = os.environ.get("VELUM_API_KEY")
        if not self.key:
            raise RuntimeError("Falta VELUM_API_KEY (en .env o en el entorno)")
        self.model = model or os.environ.get("VELUM_MODEL") or DEFAULT_MODEL
        self.cache_dir, self.log = cache_dir, log
        self.cache_only = False  # en vivo: solo se repite lo ya medido; una llamada a la red bloquearía el servidor
        self.calls = self.cached = self.errors = self.changed = self.decisions = 0

    def __call__(self, signals: list[dict], recommended: set[str]) -> set[str]:
        ids = {f"S{n}": s["node"] for n, s in enumerate(signals, 1)}
        view = [{"id": f"S{n}", **{k: v for k, v in s.items() if k not in ("node", "edge", "next")},
                 "recomendacion": "verde" if s["node"] in recommended else "normal"}
                for n, s in enumerate(signals, 1)]
        user = json.dumps({"semaforos_en_orden": view}, ensure_ascii=False)
        self.decisions += 1
        try:
            answer = self._ask(user)
            green = {ids[i] for i in answer.get("verde", []) if i in ids}
            normal = {ids[i] for i in answer.get("normal", []) if i in ids}
        except Exception as exc:  # red, cuota o respuesta inválida: manda el algoritmo
            self.errors += 1
            self._write({"error": type(exc).__name__, "obs": view})
            return recommended
        result = (recommended | green) - normal
        self.changed += result != recommended
        self._write({"obs": view, "respuesta": answer})
        return result

    def _ask(self, user: str) -> dict:
        import httpx

        key = hashlib.sha256(f"{self.model}\n{SYSTEM}\n{user}".encode()).hexdigest()
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            self.cached += 1
            return json.loads(path.read_text(encoding="utf-8"))
        if self.cache_only:
            raise LookupError("decisión fuera de la caché")
        body = {"model": self.model, "temperature": 0, "random_seed": 1, "max_tokens": 16384, "reasoning_effort": "low",
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}
        for attempt in range(5):
            r = httpx.post(VELUM_URL, json=body, headers={"Authorization": f"Bearer {self.key}"}, timeout=30)
            if r.status_code != 429 and r.status_code < 500:
                break
            time.sleep(2 ** attempt)
        r.raise_for_status()
        self.calls += 1
        answer = json.loads(r.json()["choices"][0]["message"]["content"])
        if not isinstance(answer, dict):
            raise ValueError("La respuesta no es un objeto JSON")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        return answer

    def _write(self, row: dict) -> None:
        if self.log:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")


class Controller:
    """Se pasa como `controller` a `measure_strategy`; aplica la política con los límites de seguridad."""

    def __init__(self, policy, interval_s: float = INTERVAL_S) -> None:
        self.policy, self.interval_s = policy, interval_s
        self.next_t: float | None = None
        self.since: dict[str, float] = {}  # nodo -> inicio del verde anticipado
        self.blocked: dict[str, float] = {}  # nodo -> hasta cuándo no se puede volver a adelantar

    def __call__(self, sim: Simulation, vid: str) -> None:
        veh = sim.vehicles[vid]
        if veh.t_end is not None:  # llegó: los vaciados fuera de la ruta no se sueltan solos
            for node in list(self.since):
                if sim.preempt.get(node, (None, 0, None))[2] == vid:
                    self._release(sim, node)
            return
        if (self.next_t is not None and sim.t < self.next_t - 1e-6):
            return
        self.next_t = sim.t + self.interval_s
        current = sim.edges[veh.route[veh.idx]].v  # donde va la emergencia: no se toca
        for node, start in list(self.since.items()):
            pre = sim.preempt.get(node)
            if pre is None or pre[2] != vid or node == current:  # ya cruzó o pasó a ser prioridad normal
                del self.since[node]
            elif sim.t - start >= MAX_ADVANCE_S:
                self._release(sim, node)
                self.blocked[node] = sim.t + COOLDOWN_S

        signals = signals_ahead(sim, vid)
        signals += drains_ahead(sim, vid, signals)
        for node in set(self.since) - {s["node"] for s in signals} - {current}:  # dejó de ser candidato
            self._release(sim, node)
        if not signals:
            return
        green = self.policy(signals, recommend(signals))
        for s in signals:
            node = s["node"]
            if node == current:
                continue
            if node in green and sim.t >= self.blocked.get(node, 0.0):
                if sim.force_green(s["edge"], s["next"], vid):
                    self.since[node] = sim.t
            elif node not in green and node in self.since:
                self._release(sim, node)

    def _release(self, sim: Simulation, node: str) -> None:
        sim.release_green(node)
        self.since.pop(node, None)
