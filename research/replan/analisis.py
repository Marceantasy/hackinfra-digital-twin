"""Resumen del barrido (research/replan/barrido.csv): por escenario y variante.
Compara por t_real_s (desde la salida). 'no llegó' = no terminó en 3600 s; en la media con tope cuenta como 3600 (cota inferior)."""
import csv, statistics as st, sys
CAP = 3600.0
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "research/replan/barrido.csv")))
key = lambda r: (r["scenario"], r["seed"], r["trip"])
ref = {key(r): r for r in rows if r["variant"] == "L0 ruteo_prioridad"}
ref60 = {key(r): r for r in rows if r["variant"] == "L60 ruteo_prioridad"}
tr = lambda r: float(r["t_real_s"]) if r["arrived"] == "True" else CAP
variants = list(dict.fromkeys(r["variant"] for r in rows))
for sc in dict.fromkeys(r["scenario"] for r in rows):
    print(f"\n## {sc}")
    print("| variante | n | no llegó | media (tope 3600) | mediana | p90 | Δ vs ref (media) | mejora/empeora | Δ red (s) | cola transv. | replans |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for v in variants:
        rs = [r for r in rows if r["scenario"] == sc and r["variant"] == v]
        base = ref60 if v.startswith("L60") else ref
        d = [tr(r) for r in rs]; b = [tr(base[key(r)]) for r in rs]
        diff = [x - y for x, y in zip(d, b)]
        red = st.mean(float(r["bg_total_delay_s"]) - float(base[key(r)]["bg_total_delay_s"]) for r in rs)
        print(f"| {v} | {len(rs)} | {sum(r['arrived']!='True' for r in rs)} | {st.mean(d):.1f} | {st.median(d):.1f} | {sorted(d)[int(.9*len(d))]:.1f} | "
              f"{st.mean(diff):+.1f} | {sum(x<-1 for x in diff)}/{sum(x>1 for x in diff)} | {red:+.0f} | {st.mean(float(r['cross_queue_mean']) for r in rs):.1f} | {sum(int(r['replans']) for r in rs)} |")
