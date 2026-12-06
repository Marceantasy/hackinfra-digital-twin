"""Casos que muestran qué aporta la `anticipada` frente a la prioridad sola (ver `sim/anticipada_casos.py`).

Corren sobre la red real (≈1 s cada uno). Los umbrales dejan margen sobre lo medido el 6 dic 2026 (ver
`research/anticipada-casos.md`); si el motor cambia, hay que revisar el informe, no solo los números de aquí.
"""
import pytest

from sim.anticipada_casos import CASES, run_case


def _por_politica(case: str, i: int) -> dict[str, dict]:
    return {r["policy"]: r for r in run_case(case, only=(CASES[case][i],))}


def test_control_sin_fila_empata_con_la_prioridad():
    r = _por_politica("control", 0)
    assert r["anticipada"]["delay_s"] == r["prioridad"]["delay_s"]
    assert r["anticipada"]["stops"] == r["prioridad"]["stops"]


def test_fila_en_la_ruta_ahorra_demora_y_el_vaciado_no_interviene():
    r = _por_politica("fila_ruta", 0)
    assert r["prioridad"]["delay_s"] - r["anticipada"]["delay_s"] > 10  # medido: 23,1 s contra 7,1 s
    assert r["anticipada"]["delay_s"] == r["solo_ruta"]["delay_s"]  # todo el beneficio viene del verde de la ruta


def test_la_ambulancia_atrapada_llega_mucho_antes():
    r = _por_politica("congestion", 1)  # semilla 5: la prioridad sola tarda 208 s de demora
    assert r["anticipada"]["arrived"] and r["prioridad"]["arrived"]
    assert r["anticipada"]["delay_s"] < r["prioridad"]["delay_s"] / 4


def test_vaciar_salidas_llenas_suma_sobre_el_verde_de_la_ruta():
    r = _por_politica("vaciado", 0)  # semilla 6 P→O: 32,7 s sin vaciado contra 24,6 s
    assert r["anticipada"]["delay_s"] < r["solo_ruta"]["delay_s"] - 3


@pytest.mark.parametrize("case", CASES)
def test_nunca_peor_que_la_prioridad_y_poco_costo_en_las_transversales(case):
    for i in range(len(CASES[case])):
        r = _por_politica(case, i)
        base, ant = r["prioridad"], r["anticipada"]
        assert ant["arrived"] or not base["arrived"]
        assert ant["delay_s"] <= base["delay_s"] + 0.5
        # el taco no se traslada a las transversales: la cola máxima crece menos de 10 % (más 5 autos de holgura)
        assert ant["cross_queue_max"] <= base["cross_queue_max"] * 1.10 + 5
