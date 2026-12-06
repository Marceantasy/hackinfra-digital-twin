"""Fluidez de la demo: movimiento suave, red precalentada, reinicio que espera emergencias y ciclo según el perfil."""
import asyncio
import math
from pathlib import Path

import api.main as am
from sim.frames import BRAKE, CATCHUP, SNAP_CROSS_M, SmoothFrames
from sim.scenario import build_scenario

ROOT = Path(__file__).resolve().parent.parent
MOCK, DATA = ROOT / "data" / "mock", ROOT / "data"


def _dist(a, b):
    k = math.cos(math.radians(a[1]))
    return math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111_320


def test_movimiento_suave_sin_saltos_ni_retrocesos():
    sc = build_scenario(DATA if (DATA / "network.geojson").exists() else MOCK, demand_mult=1.0, horizon_s=1800, seed=3)
    sc.sim.run(900)
    sf = SmoothFrames(sc.net)
    vmax = max(e.maxspeed_kmh for e in sc.net.edges.values()) / 3.6
    prev, dt, moves, snaps = {}, 0.25, 0, []
    normal = 2.0 * vmax * dt * 1.05 + 0.5  # hasta 2× vmax cuando se apura para no cruzar tarde un rojo
    for k in range(400):
        sc.sim.run(sc.sim.t + dt)
        fr = sf.build(sc.sim)
        for v in fr["vehicles"]:
            p = (v["lon"], v["lat"])
            if v["id"] in prev:
                moves += 1
                jump = _dist(p, prev[v["id"]])
                if jump > normal:
                    snaps.append(jump)
            assert v["speed"] <= 2.0 * vmax + 1e-6
            prev[v["id"]] = p
    # en 0,25 s nadie se mueve más de lo que permite la velocidad máxima, salvo el cruce a tiempo de un
    # semáforo que ya cambió (salto acotado y excepcional, para no dibujar una pasada en rojo)
    assert len(snaps) <= 0.001 * moves, (len(snaps), moves)
    assert all(j <= SNAP_CROSS_M + normal for j in snaps), max(snaps)


def test_nunca_adelanta_al_motor_ni_retrocede():
    sc = build_scenario(MOCK, demand_mult=1.5, horizon_s=1800, seed=1)
    sc.sim.run(300)
    sf = SmoothFrames(sc.net)
    last = {}
    for _ in range(300):
        sc.sim.run(sc.sim.t + 0.5)
        sf.build(sc.sim)
        for vid, (d, v, cum) in sf._st.items():
            if vid in last:  # entre dos frames (la primera aparición puede quedar unos metros antes del arco)
                assert d >= last[vid] - 1e-9, "no retrocede"
            last[vid] = d
            veh = sc.sim.vehicles[vid]
            e = sc.sim.edges[veh.route[veh.idx]]
            assert d <= cum[veh.idx + 1] + 1e-6, "no pasa el final del arco donde está en el motor (no cruza rojos)"
            assert v >= 0


def test_frenado_progresivo_al_llegar_a_una_fila():
    # un auto llega a un rojo: en el dibujo desacelera en varios frames en vez de detenerse en uno
    from sim.engine import Edge, Signal, Simulation
    from sim.network import Network
    xy = {"a": (0.0, 0.0), "b": (0.003, 0.0), "c": (0.006, 0.0)}
    edges = {"ab": Edge("ab", "a", "b", 330, 1, 50), "bc": Edge("bc", "b", "c", 330, 1, 50)}
    net = Network(edges, {"ab": [xy["a"], xy["b"]], "bc": [xy["b"], xy["c"]]},
                  {"ab": [0.0, 330.0], "bc": [0.0, 330.0]}, xy, {n: "none" for n in xy})
    sim = Simulation(list(edges.values()), {"b": Signal("b", 200, [(100, set()), (100, {("ab", "bc")})])})
    sim.add_vehicle(["ab", "bc"], t=0, vid="x")
    sf = SmoothFrames(net)
    speeds = []
    for _ in range(160):
        sim.run(sim.t + 0.25)
        speeds.append(next(v["speed"] for v in sf.build(sim)["vehicles"] if v["id"] == "x"))
    braking = [s for s in speeds if 0.5 < s < 13.0]
    assert len(braking) >= 8, "baja de velocidad en varios frames"
    drops = [a - b for a, b in zip(speeds, speeds[1:]) if a > b]
    assert max(drops) <= BRAKE * 0.25 * 1.6 + 0.6, f"sin frenazos bruscos: {max(drops):.2f} m/s en 0,25 s"


def test_red_precalentada_al_iniciar():
    m = am.SimManager(MOCK)
    assert m.sc.sim.t == am.WARMUP_S
    assert m.frame()["vehicles"], "hay tráfico desde el primer frame"
    m.start(am.SimStart(demand_mult=1.5))
    assert m.sc.sim.t == am.WARMUP_S, "mover el slider también parte precalentado"


def test_ciclo_segun_el_perfil():
    m = am.SimManager(MOCK)  # mock: 6 + 6 bloques de 15 min = 3 h
    assert m.cycle_s == 3 * 3600
    m.start(am.SimStart(period="valle"))
    assert m.cycle_s == 6 * 900


def test_reinicio_espera_a_la_emergencia_en_camino():
    m = am.SimManager(MOCK)
    m.speed = 100
    while m.sc.sim.t < m.cycle_s - 30:
        m.step(0.25)
    r = asyncio.run(m.trip(am.TripRequest(origin=(-33.43, -70.62), dest=(-33.4273, -70.6168))))
    old = m.sc
    while m.sc is old and old.sim.vehicles[r["vehicle_id"]].t_end is None:
        m.step(0.25)
    assert m.sc is old, "no se reinició mientras la emergencia iba en camino"
    for _ in range(20):
        m.step(1.0)
    assert m.sc is not old, "se reinicia después de que llega"


def test_frames_informan_la_prioridad_activa():
    from sim.engine import Edge, Signal, Simulation
    from sim.frames import build_frame
    from sim.network import Network
    xy = {"a": (0.0, 0.0), "b": (0.003, 0.0), "c": (0.006, 0.0), "m": (0.003, 0.003)}
    specs = {"ab": ("a", "b"), "bc": ("b", "c"), "mb": ("m", "b")}
    edges = {k: Edge(k, u, v, 330, 1, 50) for k, (u, v) in specs.items()}
    net = Network(edges, {k: [xy[u], xy[v]] for k, (u, v) in specs.items()},
                  {k: [0.0, 330.0] for k in specs}, xy, {n: "none" for n in xy})
    sim = Simulation(list(edges.values()), {"b": Signal("b", 90, [(60, {("mb", "bc")}), (30, {("ab", "bc")})])})
    sim.add_vehicle(["ab", "bc"], t=0, special="ambulancia", vid="amb", priority=True)
    sim.run(1)
    sig = next(s for s in build_frame(sim, net)["signals"] if s["node_id"] == "b")
    assert sig["preempt"] and sig["preempt_edge"] == "ab" and sig["preempt_green"] is False  # en despeje
    sim.run(6)
    sig = next(s for s in build_frame(sim, net)["signals"] if s["node_id"] == "b")
    assert sig["preempt_green"] is True
