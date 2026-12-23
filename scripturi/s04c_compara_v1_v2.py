# s04c: compara PRII v1 si v2 pe aceleasi zile; AUC fata de GPSJam prin doua metode independente
# (1) ranguri Mann-Whitney, (2) curba ROC trapezoidala pe praguri) + alarma falsa pe zone curate (GPSJam verde, PRII<0,9).
# Utilizare: python -P s04c_compara_v1_v2.py dir_rezultate ZI1 ZI2 ...  -> dir_rezultate/comparatie_v1_v2.csv
# Apelat de: ruleaza_zilnic.py
import sys, os, numpy as np, pandas as pd

R = sys.argv[1]
rows = []


def auc_rang(s, y):
    r = pd.Series(s).rank().values
    n1 = y.sum()
    n0 = len(y) - n1
    return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def auc_roc(s, y):
    o = np.argsort(-s, kind="mergesort")
    s, y = s[o], y[o]
    i = np.r_[np.where(np.diff(s))[0], len(s) - 1]
    tp = np.r_[0, np.cumsum(y)[i]] / y.sum()
    fp = np.r_[0, np.cumsum(~y)[i]] / (~y).sum()
    return float(np.sum(np.diff(fp) * (tp[1:] + tp[:-1]) / 2))


for z in sys.argv[2:]:
    c = pd.read_csv(os.path.join(R, z, "s03", "comparatie_gpsjam_A_orice_raport.csv"))[["hex", "clasa_gj"]]
    for v, dd in (("v1", "s04"), ("v2", "s04_v2")):
        x = pd.read_csv(os.path.join(R, z, dd, "prii_hex_banda.csv"))
        hm = x.dropna(subset=["PRII"]).groupby("hex").PRII.min().reset_index().merge(c, on="hex")
        y = (hm.clasa_gj == "rosu").values
        s = 1 - hm.PRII.values
        ver = hm[hm.clasa_gj == "verde"]
        rows.append(
            dict(
                zi=z,
                versiune=v,
                hex_validare=len(hm),
                rosii=int(y.sum()),
                AUC_ranguri=round(auc_rang(s, y), 4),
                AUC_ROC=round(auc_roc(s, y), 4),
                verzi=len(ver),
                alarme_false=int((ver.PRII < 0.9).sum()),
                rata_alarma_falsa=round(float((ver.PRII < 0.9).mean()), 4),
                celule_artefact_I95_R05=int(((x.I >= 0.95) & (x.R < 0.05)).sum()),
            )
        )
t = pd.DataFrame(rows)
t.to_csv(os.path.join(R, "comparatie_v1_v2.csv"), index=False)
print(t.to_string(index=False))
