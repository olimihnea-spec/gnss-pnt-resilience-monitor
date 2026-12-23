# s03: hexagoane zilnice din adsb.lol (metoda GPSJam: aeronave bune/degradate, p=100(rau-1)/(bun+rau))
#      si comparatia cu GPSJam din aceeasi zi. Utilizare: python -P s03_hex_gpsjam.py dir_s02 gpsjam.csv dir_iesire
# Apelat de: ruleaza_zilnic.py
import sys, os, pandas as pd, numpy as np

d = pd.read_csv(os.path.join(sys.argv[1], "avion_hex_banda.csv"))
g = pd.read_csv(sys.argv[2])
out = sys.argv[3]
os.makedirs(out, exist_ok=True)
a = d.groupby(["avion", "hex"], as_index=False)[["n_bun", "n_degradat"]].sum()
a = a[(a.n_bun + a.n_degradat) > 0]


def clasa(p):
    return np.where(p > 10, "rosu", np.where(p > 2, "galben", "verde"))


rez = {}
for var, mask in [("A_orice_raport", a.n_degradat > 0), ("B_majoritate", a.n_degradat > a.n_bun)]:
    h = a.assign(rau=mask).groupby("hex").agg(bun=("rau", lambda x: (~x).sum()), rau=("rau", "sum")).reset_index()
    h["p"] = 100 * (h.rau - 1) / (h.bun + h.rau)
    h["clasa"] = clasa(h.p)
    g2 = g.rename(columns={"count_good_aircraft": "bun_gj", "count_bad_aircraft": "rau_gj"})
    g2["p_gj"] = 100 * (g2.rau_gj - 1) / (g2.bun_gj + g2.rau_gj)
    g2["clasa_gj"] = clasa(g2.p_gj)
    m = h.merge(g2, on="hex", how="inner")
    m = m[((m.bun + m.rau) >= 10) & ((m.bun_gj + m.rau_gj) >= 10)]
    rn, rg = m.clasa == "rosu", m.clasa_gj == "rosu"
    tp = (rn & rg).sum()
    fp = (rn & ~rg).sum()
    fn = (~rn & rg).sum()
    tn = (~rn & ~rg).sum()
    N = len(m)
    po = (tp + tn) / N
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / N**2
    kappa = (po - pe) / (1 - pe) if pe < 1 else np.nan
    rho = m[["p", "p_gj"]].rank().corr().iloc[0, 1]
    rez[var] = dict(
        hex_adsblol=len(h),
        hex_comune_min10=N,
        rosii_adsblol=int(rn.sum()),
        rosii_gpsjam=int(rg.sum()),
        ambele_rosii=int(tp),
        jaccard=round(tp / max(1, tp + fp + fn), 3),
        kappa=round(kappa, 3),
        spearman_p=round(rho, 3),
        acord_clase=round((m.clasa == m.clasa_gj).mean(), 3),
    )
    h.to_csv(os.path.join(out, f"hex_{var}.csv"), index=False)
    m.to_csv(os.path.join(out, f"comparatie_gpsjam_{var}.csv"), index=False)
r = pd.DataFrame(rez).T
print(r.to_string())
r.to_csv(os.path.join(out, "sumar_comparatie_gpsjam.csv"))
