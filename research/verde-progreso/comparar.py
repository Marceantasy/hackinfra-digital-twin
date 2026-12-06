import csv, statistics as st
D="research/verde-progreso/"
CAP=3600.0
def load(n): return list(csv.DictReader(open(D+n)))
key=lambda r:(r["scenario"],r["seed"],r["trip"])
def pick(rows,pref): return {key(r):r for r in rows if r["variant"].startswith(pref)}
def dl(r): return float(r["delay_s"]) if r["delay_s"] not in ("",None) and r["arrived"]!="False" else CAP
V={"techo fijo 60 s (E1, hoy)":"fijo.csv","progreso, estancado 30 s":"p2_prog30.csv","progreso, estancado 15 s":"p2_prog15.csv",
   "progreso, estancado 60 s":"prog60.csv","progreso 30 s + cooldown 10 s":"p2_prog30c10.csv"}
R={n:load(f) for n,f in V.items()}
pr=pick(R["techo fijo 60 s (E1, hoy)"],"prioridad")
for sc in ("calibrado","general125","general150","avenida","entradas"):
    ks=[k for k in pr if k[0]==sc]; print(f"\n{sc}")
    for n,rows in R.items():
        d=pick(rows,"adaptativo"); dm=[dl(d[k]) for k in ks]; nal=sum(d[k]["arrived"]=="False" for k in ks)
        red=st.mean(float(d[k]["bg_total_delay_s"])-float(pr[k]["bg_total_delay_s"]) for k in ks)
        cq=st.mean(float(d[k]["cross_queue_mean"]) for k in ks)
        print(f"  {n:30s} media {st.mean(dm):7.1f} mediana {st.median(dm):6.1f} p90 {sorted(dm)[int(.9*len(dm))]:7.1f} no llegó {nal} Δred {red:+8.0f} cola transv. {cq:5.1f}")
