"""El bucle en vivo y los despachos no se rompen si se reinicia la simulación (slider) al mismo tiempo."""
import asyncio
import threading
from pathlib import Path

import api.main as am

DATA = Path(__file__).resolve().parent.parent / "data"


def test_start_en_otro_hilo_no_interfiere_con_el_bucle_ni_con_los_despachos():
    m = am.SimManager(DATA)
    m.speed = 20
    errors = []

    def slider():
        try:
            for mult in (1.1, 1.3, 1.5, 0.8, 1.0, 1.2):
                m.start(am.SimStart(demand_mult=mult))
        except Exception as e:  # pragma: no cover - se reporta abajo
            errors.append(e)

    th = threading.Thread(target=slider)
    th.start()
    steps = trips = 0
    while th.is_alive():
        m.step(0.25)
        m.frame()
        steps += 1
        if steps % 7 == 0:
            r = asyncio.run(m.trip(am.TripRequest(origin=(-33.4545, -70.612), dest=(-33.4545, -70.597),
                                                  strategy="anticipada_ruteo")))
            assert r["t_real_s"] > 0
            trips += 1
    th.join()
    assert not errors, errors
    assert steps > 0 and trips >= 0


def test_el_bucle_en_vivo_sobrevive_a_un_error():
    calls = []

    class Flaky:
        clients = set()

        def step(self, dt):
            calls.append(dt)
            if len(calls) == 1:
                raise IndexError("falla simulada")

        async def broadcast(self):
            pass

        def pop_calls(self):  # turno SAMU (F2): sin llamadas
            return []

    old = am.mgr
    am.mgr = Flaky()
    try:
        async def run():
            task = asyncio.create_task(am._sim_loop())
            await asyncio.sleep(am.TICK_S * 4.5)
            task.cancel()
        asyncio.run(run())
    finally:
        am.mgr = old
    assert len(calls) >= 3, "siguió dando pasos después del error"
