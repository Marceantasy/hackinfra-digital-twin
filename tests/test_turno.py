"""F2: turno de llamadas SAMU con ida y vuelta al hospital (docs/handoff-funcionalidades.md, decisión 0025)."""
import asyncio
import os
import time
from pathlib import Path

import api.main as am

DATA = Path(__file__).resolve().parent.parent / "data"


def _manager(seed, rate=30):
    m = am.SimManager(DATA)
    m.speed = 20
    m.shift.start(am.CallsStart(rate_per_h=rate, seed=seed), m.sc.sim.t, m.sc.net)
    return m


def _pasos(m, n, despachar=False):
    """Avanza n pasos; si `despachar`, mide cada tramo apenas aparece (como el bucle en vivo)."""
    out = []
    for _ in range(n):
        m.step(0.25)
        for c in m.pop_calls():
            out.append(c)
            if despachar:
                asyncio.run(m.run_call(c))
    return out


def test_mismas_llamadas_con_la_misma_semilla_y_solo_ambulancias_desde_el_hospital():
    a = _pasos(_manager(7), 400)
    b = _pasos(_manager(7), 400)
    assert a and [(c["n"], c["dest"]) for c in a] == [(c["n"], c["dest"]) for c in b]
    m = _manager(7)
    hosp = m.sc.net.node_xy[m.sc.net.nearest_node(*am.SHIFT_HOSPITAL[1:])]
    assert all(c["leg"] == "ida" and c["vehicle_type"] == "ambulancia" for c in a)
    assert all(c["origin"] == (hosp[1], hosp[0]) for c in a)
    assert [x["dest"] for x in _pasos(_manager(8), 400)] != [x["dest"] for x in a]


def test_ida_atencion_y_vuelta_al_hospital():
    m = _manager(3, rate=12)
    legs = _pasos(m, 1200, despachar=True)
    idas = [c for c in legs if c["leg"] == "ida"]
    vueltas = [c for c in legs if c["leg"] == "vuelta"]
    assert idas and vueltas, "después de atender, la ambulancia vuelve"
    hosp = m.shift.hospital["pos"]
    for v in vueltas:
        call = m.shift.calls[v["n"]]
        assert v["origin"] == call["dest"] and v["dest"] == hosp  # del lugar al hospital
        # la vuelta sale después de llegar + la atención en el lugar
        assert call["ida"]["t_arrive"] + am.SHIFT_ON_SCENE_S <= m.shift.now(m.sc.sim.t)
    st = m.calls_stats()
    assert st["hospital"]["label"] == "Hospital de Carabineros"
    done = [r for r in st["recent"] if r["arrived"]]
    assert st["n_arrived"] >= 1 and done
    for r in done:
        assert r["phase"] == "en_hospital"
        assert r["total_s"] >= r["ida_s"] + am.SHIFT_ON_SCENE_S + r["vuelta_s"] - 1  # llamada → hospital
        assert r["base_total_s"] == round(r["base_ida_s"] + am.SHIFT_ON_SCENE_S + r["base_vuelta_s"], 1)
    for k in ("chosen", "base"):
        assert 0 <= st[k]["pct_under"] <= 100 and st[k]["mean_total_s"] > 0
    # Contra la referencia realista (`base_rojo`: GPS con tráfico que cruza en rojo) la anticipada YA NO mejora siempre en un turno con
    # saturación: aquí promedia 545 s contra 532 s, y p90 448 s contra 336 s (decisión 0028, enmienda). Se comprueba que se midan, no un orden.
    assert st["chosen"]["mean_delay_s"] > 0 and st["base"]["mean_delay_s"] > 0
    assert {r["phase"] for r in st["recent"]} <= {"ida", "en_lugar", "vuelta", "en_hospital", "sin_ruta", "interrumpida"}


def test_detener_descarta_tramos_en_curso():
    m = _manager(5)
    calls = _pasos(m, 400)
    m.stop_shift()
    asyncio.run(m.run_call(calls[0]))  # de un turno anterior: se descarta
    st = m.calls_stats()
    assert not st["running"] and st["n_measured"] == 0


def test_reinicio_del_ciclo_no_rompe_las_estadisticas_e_interrumpe_lo_que_iba_a_medias():
    m = _manager(3, rate=12)
    _pasos(m, 1500, despachar=True)
    before = m.calls_stats()
    assert before["n_arrived"] >= 1
    m.pop_calls()
    t_before = m.sc.sim.t
    m.cycle_s = m.sc.sim.t  # fuerza el reinicio del ciclo (espera a las emergencias en camino, hasta un tope)
    for _ in range(4000):
        prev = m.calls_stats()  # lo último antes del reinicio
        m.step(0.25)
        m.pop_calls()  # lo que aparezca mientras espera no se mide
        if m.sc.sim.t < t_before:
            break
    assert m.sc.sim.t < t_before, "la simulación se reinició"
    before = prev
    after = m.calls_stats()
    assert after["n_arrived"] == before["n_arrived"] and after["chosen"] == before["chosen"]
    old = max(r["n"] for r in before["recent"])
    for r in after["recent"]:
        if r["n"] <= old:  # las de antes del reinicio: terminadas, o interrumpidas si iban de ida o atendiendo
            assert r["phase"] in ("en_hospital", "vuelta", "interrumpida", "sin_ruta")
    new = _pasos(m, 800, despachar=True)
    assert new and new[0]["n"] > old
    assert m.calls_stats()["recent"][0]["n"] == max(c["n"] for c in new)


def test_llamadas_en_cola_de_antes_del_reinicio_se_descartan():
    m = _manager(4)
    for _ in range(300):  # se acumulan sin despachar
        m.step(0.25)
    assert m._pending_calls
    m.cycle_s = m.sc.sim.t
    m.step(0.25)
    assert all(c["epoch"] == m.shift.epoch for c in m.pop_calls())


def test_api_turno_con_estres():
    os.environ["DATA_DIR"] = str(DATA)
    from fastapi.testclient import TestClient
    with TestClient(am.app) as client:
        client.post("/sim/control", json={"action": "play", "speed": 100})
        r = client.post("/calls/start", json={"rate_per_h": 30, "strategy": "anticipada_ruteo", "seed": 2})
        assert r.status_code == 200 and r.json()["running"] and r.json()["shift_id"] and r.json()["hospital"]
        assert client.post("/calls/start", json={"rate_per_h": 99}).status_code == 422
        t0 = client.get("/sim/state").json()["summary"]["t"]
        for _ in range(3):  # despachos manuales mezclados con los tramos del turno
            client.post("/trip", json={"origin": [-33.4545, -70.612], "dest": [-33.4545, -70.597], "strategy": "anticipada_ruteo"})
            time.sleep(1.0)
        st = client.get("/calls/stats").json()
        for _ in range(30):
            if st["n_measured"] >= 1:
                break
            time.sleep(0.5)
            st = client.get("/calls/stats").json()
        assert st["n_called"] >= 1 and st["n_measured"] >= 1, st
        assert client.get("/sim/state").json()["summary"]["t"] > t0, "el reloj sigue vivo"
        client.post("/sim/start", json={"demand_mult": 1.0})  # el slider detiene y limpia el turno
        st = client.get("/calls/stats").json()
        assert not st["running"] and st["n_called"] == 0
