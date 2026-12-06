"""A1 (avance gradual en filas) y A2 (una emergencia no adelanta a otra) en el dibujo de la API en vivo."""
import asyncio
import math
from pathlib import Path

import api.main as am
from sim.engine import Edge, Signal, Simulation
from sim.frames import ORDER_GAP, SmoothFrames, VEH_LEN_M
from sim.network import Network

DATA = Path(__file__).resolve().parent.parent / "data"


def _corredor():
    xy = {"a": (0.0, 0.0), "b": (0.0027, 0.0), "c": (0.0054, 0.0)}
    E = {"ab": Edge("ab", "a", "b", 300, 1, 50), "bc": Edge("bc", "b", "c", 300, 1, 50)}
    net = Network(E, {"ab": [xy["a"], xy["b"]], "bc": [xy["b"], xy["c"]]},
                  {"ab": [0.0, 300.0], "bc": [0.0, 300.0]}, xy, {n: "none" for n in xy})
    return E, net, xy


def test_fila_avanza_de_forma_continua_al_descargar():
    E, net, xy = _corredor()
    sim = Simulation(list(E.values()), {"b": Signal("b", 200, [(80, set()), (120, {("ab", "bc")})])})
    for k in range(18):
        sim.add_vehicle(["ab", "bc"], t=k * 2.0, vid=f"v{k:02d}")
    sf = SmoothFrames(net)
    quieto = {}
    worst = 0.0
    while sim.t < 200:
        sim.run(sim.t + 0.25)
        for v in sf.build(sim)["vehicles"]:
            if sim.t < 80 or v["lon"] >= xy["b"][0] - 1e-6:
                continue  # solo durante el verde y antes de cruzar
            quieto[v["id"]] = quieto.get(v["id"], 0) + 0.25 if v["speed"] < 0.3 else 0
            worst = max(worst, quieto[v["id"]])
    # antes: hasta 6 s quieto y luego avance de 7 m; ahora la fila repta mientras descarga
    assert worst <= 1.0, worst


def test_los_que_llegan_a_una_fila_no_se_apilan():
    E, net, xy = _corredor()
    sim = Simulation(list(E.values()), {"b": Signal("b", 400, [(380, set()), (20, {("ab", "bc")})])})
    for k in range(8):
        sim.add_vehicle(["ab", "bc"], t=k * 1.0, vid=f"v{k}")
    sf = SmoothFrames(net)
    for _ in range(int(60 / 0.25)):  # todos esperando el rojo
        sim.run(sim.t + 0.25)
        sf.build(sim)
    locs = sorted(st[0] for st in sf._st.values())
    gaps = [b - a for a, b in zip(locs, locs[1:])]
    assert min(gaps) >= ORDER_GAP * VEH_LEN_M - 1e-6, gaps


def test_una_emergencia_no_adelanta_a_otra():
    for strategy in ("base", "anticipada_ruteo"):
        m = am.SimManager(DATA)
        m.speed = 1
        o, d = (-33.4545, -70.612), (-33.4545, -70.597)
        a = asyncio.run(m.trip(am.TripRequest(origin=o, dest=d, strategy=strategy)))
        for _ in range(16):  # 4 s después sale la segunda, por la misma ruta
            m.step(0.25)
            m.frame()
        b = asyncio.run(m.trip(am.TripRequest(origin=o, dest=d, strategy=strategy)))
        A, B = m.sc.sim.vehicles[a["vehicle_id"]], m.sc.sim.vehicles[b["vehicle_id"]]
        same_route = A.route == B.route
        while B.t_end is None and m.sc.sim.t < 4000:
            m.step(0.25)
            m.frame()
            sa, sb = m.frames._st.get(A.id), m.frames._st.get(B.id)
            if same_route and sa and sb:
                assert sb[0] <= sa[0] + 1e-6, f"{strategy}: la segunda se dibuja delante de la primera"
        if same_route:
            assert A.t_end is not None and A.t_end <= B.t_end, f"{strategy}: la segunda llegó antes"


def test_no_adelanta_con_estrategias_mezcladas():
    """Bug reportado: con base + base + anticipada_ruteo, la 3.ª ambulancia se dibujaba delante de las otras cuando la de
    adelante ya había cruzado en el motor pero su dibujo seguía en la cuadra (la regla agrupaba por cuadra del motor)."""
    import itertools
    m = am.SimManager(DATA)
    m.speed = 1
    o, d = (-33.4545, -70.612), (-33.4545, -70.597)
    ids = []
    for st in ("base", "base", "anticipada_ruteo"):
        ids.append(asyncio.run(m.trip(am.TripRequest(origin=o, dest=d, strategy=st)))["vehicle_id"])
        for _ in range(12):
            m.step(0.25)
            m.frame()
    V = [m.sc.sim.vehicles[v] for v in ids]
    assert V[0].route == V[1].route  # `anticipada_ruteo` puede elegir otra ruta (A* con colas): solo se compara la misma ruta
    while any(v.t_end is None for v in V) and m.sc.sim.t < 6000:
        m.step(0.25)
        m.frame()
        for a, b in itertools.combinations(V, 2):  # a salió antes que b
            if a.route != b.route:
                continue
            sa, sb = m.frames._st.get(a.id), m.frames._st.get(b.id)
            if sa and sb:
                assert sb[0] <= sa[0] + 0.5, f"{b.id} se dibuja delante de {a.id} en t={m.sc.sim.t}"
