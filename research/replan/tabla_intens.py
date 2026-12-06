"""Tabla de intensidades del verde propagado: media / p90 / viajes que mejoran-empeoran contra `anticipada_ruteo` (sin propagar)."""
import csv, statistics as st, sys
from pathlib import Path
D = Path("research/replan/intens")
ref = {(r["scenario"], r["seed"], r["trip"]): r for r in csv.DictReader(open("research/replan/vs-anticipada.csv")) if r["variant"] == "L0 anticipada_ruteo"}
tr = lambda r: float(r["t_real_s"]) if r["arrived"] == "True" else 3600.0
order = ["base", "k8", "s5", "fill07", "fill05", "hold120", "cool10", "intenso"]
scs = ["avenida", "entradas", "general150", "calibrado"]
print("| config | " + " | ".join(f"{s} media / p90 / mej-emp" for s in scs) + " | Δ red total (s) | verdes propagados |")
print("|---|" + "---|" * (len(scs) + 2))
for n in [o for o in order if (D / f"{o}.csv").exists()]:
    rows = list(csv.DictReader(open(D / f"{n}.csv")))
    cells, red, sp = [], 0.0, 0
    for sc in scs:
        rs = [r for r in rows if r["scenario"] == sc]
        d = [tr(r) for r in rs]; diff = [tr(r) - tr(ref[(sc, r["seed"], r["trip"])]) for r in rs]
        cells.append(f"{st.mean(d):.0f} / {sorted(d)[int(.9*len(d))]:.0f} / {sum(x<-1 for x in diff)}-{sum(x>1 for x in diff)}")
        red += sum(float(r["bg_total_delay_s"]) - float(ref[(sc, r["seed"], r["trip"])]["bg_total_delay_s"]) for r in rs)
    sp = sum(int(r["spill_greens"]) for r in rows)
    print(f"| {n} | " + " | ".join(cells) + f" | {red:+.0f} | {sp} |")
refrows = [r for r in ref.values()]
cells = []
for sc in scs:
    d = [tr(r) for r in refrows if r["scenario"] == sc]
    cells.append(f"{st.mean(d):.0f} / {sorted(d)[int(.9*len(d))]:.0f} / –")
print("| *sin propagar (ref)* | " + " | ".join(cells) + " | 0 | 0 |")
