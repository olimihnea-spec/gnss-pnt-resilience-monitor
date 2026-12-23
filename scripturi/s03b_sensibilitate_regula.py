# s03b: cat de mult conteaza regula "avion degradat in hexagon" pentru acordul cu GPSJam (sensibilitate)
# Apelat de: manual sau sarcina Windows (vezi docs/HARTA_SCRIPTURI.md)
import sys, os, pandas as pd, numpy as np

d = pd.read_csv(os.path.join(sys.argv[1], "avion_hex_banda.csv"), usecols=["avion", "hex", "n_bun", "n_degradat"])
g = pd.read_csv(sys.argv[2])
a = d.groupby(["avion", "hex"], as_index=False)[["n_bun", "n_degradat"]].sum()
a = a[(a.n_bun + a.n_degradat) > 0]
g["p"] = 100 * (g.count_bad_aircraft - 1) / (g.count_good_aircraft + g.count_bad_aircraft)
g["tot"] = g.count_good_aircraft + g.count_bad_aircraft
rez = []
for nume, m in [
    (">=1 raport", a.n_degradat >= 1),
    (">=3 rapoarte", a.n_degradat >= 3),
    (">=5 rapoarte", a.n_degradat >= 5),
    (">=10 rapoarte", a.n_degradat >= 10),
    (">=25% rapoarte", a.n_degradat >= 0.25 * (a.n_bun + a.n_degradat)),
    (">50% rapoarte", a.n_degradat > a.n_bun),
]:
    h = a.assign(r=m).groupby("hex").agg(n=("r", "size"), r=("r", "sum")).reset_index()
    h["p"] = 100 * (h.r - 1) / h.n
    x = h.merge(g, on="hex", suffixes=("", "_gj"))
    x = x[(x.n >= 10) & (x.tot >= 10)]
    R = x.p > 10
    G = x.p_gj > 10
    tp = (R & G).sum()
    rez.append(
        (
            nume,
            int(R.sum()),
            int(G.sum()),
            int(tp),
            round(tp / max(1, G.sum()), 3),
            round(tp / max(1, R.sum()), 3),
            round(tp / max(1, (R | G).sum()), 3),
        )
    )
print(
    pd.DataFrame(
        rez, columns=["regula", "rosii_noi", "rosii_gpsjam", "ambele", "recall", "precizie", "jaccard"]
    ).to_string(index=False)
)
