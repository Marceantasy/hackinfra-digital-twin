import sys, statistics as st, itertools
sys.path.insert(0, ".")
from concurrent.futures import ProcessPoolExecutor
import sim.engine as E
from sim.dose_sweep import build
from sim.metrics import corridor_of, measure_strategy
from sim.scenario import ROOT
from sim.sweep import default_trips

import os
E.ETA_CONGESTION = os.environ.get("ETACONG", "1") == "1"
REC = {}
_arm, _tm = E.Simulation._arm_adaptive, E.Simulation.trip_metrics
def arm(self, veh):
    if veh.adapt is not None and veh.id not in REC:   # primera vez: ETA estimada al nacer
        REC[veh.id] = {j: self._adapt_eta(veh, j) - self.t for j in range(veh.idx, len(veh.route) - 1)
                       if self.edges[veh.route[j]].v in self.signals}
        REC[veh.id]["t0"] = self.t
    return _arm(self, veh)
def tm(self, vid):
    return _tm(self, vid)
E.Simulation._arm_adaptive = arm

def job(scenario, seed, trip, t0=1200):
    REC.clear()
    sim, net, router = build(ROOT / "data", scenario, seed, t0 + 3600)
    sim.dose_compensation = False; sim.run(t0)
    name, o, d = default_trips(net, router)[trip]
    corridor = corridor_of(net, router.route(o, d))
    cap = {}
    _t = E.Simulation.trip_metrics
    def grab(self, vid):
        v = self.vehicles[vid]; cap["log"] = list(v.edge_log); cap["t_spawn"] = v.t_spawn
        return _t(self, vid)
    E.Simulation.trip_metrics = grab
    try:
        measure_strategy(sim, net, router, corridor, o, d, "prioridad", adapt=9.0)
    finally:
        E.Simulation.trip_metrics = _t
    rec = REC.get("emergencia", {}); out = []
    for j, est in rec.items():
        if j == "t0" or j >= len(cap.get("log", [])): continue
        real = cap["log"][j][2] - rec["t0"]      # cruza la línea del cruce j
        out.append((est, real))
    return scenario, out

if __name__ == "__main__":
    scs = ["calibrado", "general125", "general150", "avenida", "entradas"]
    jobs = list(itertools.product(scs, [5, 6, 7, 8], [0, 1, 2, 3]))
    res = {s: [] for s in scs}
    with ProcessPoolExecutor(10) as pool:
        for sc, out in [f.result() for f in [pool.submit(job, *j) for j in jobs]]:
            res[sc] += out
    bins = [(0, 30), (30, 60), (60, 120), (120, 1e9)]
    for sc in scs:
        allp = [(e, r) for e, r in res[sc] if r > 5]
        rel = [abs(r - e) / r for e, r in allp]; sub = [(r - e) / r for e, r in allp]
        print(f"{sc:11s} cruces {len(allp):3d}  error relativo |real−ETA|/real: mediana {st.median(rel):5.2f} media {st.mean(rel):5.2f}  | sesgo (real−ETA)/real media {st.mean(sub):+5.2f}")
        for lo, hi in bins:
            xs = [(e, r) for e, r in allp if lo <= r < hi]
            if xs:
                print(f"     real {lo:>3}-{min(hi,999):>3} s n={len(xs):3d}  ETA/real media {st.mean(e / r for e, r in xs):4.2f}  mediana {st.median(e / r for e, r in xs):4.2f}  peor subestima {min(e / r for e, r in xs):4.2f}  sobreestima máx {max(e / r for e, r in xs):4.2f}")
