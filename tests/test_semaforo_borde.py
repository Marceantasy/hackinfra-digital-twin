"""El borde de fase no debe dejar el motor reagendando el mismo instante para siempre."""
from sim.engine import Signal


def test_next_green_coincide_con_allows_en_el_borde():
    mov = ("a", "b")
    sig = Signal("n", 42.8, [(10.0, {mov}), (5.0, set()), (22.8, {("c", "d")}), (5.0, set())])
    for k in range(1, 500):
        for t in (k * 42.8 - 1.0, k * 42.8):
            green = sig.next_green(mov, t)
            assert sig.allows(mov, green), (k, t, green)
