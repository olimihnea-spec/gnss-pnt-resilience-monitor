# s04: PRII pe hexagon x banda (I integritate, T consistenta temporala, R refacere), coroborarea episoadelor,
#      continente si validarea fata de GPSJam (AUC). Utilizare: python -P s04_prii.py dir_s02 dir_s03 geojson_tari dir_iesire [tau0=300] [ferestra=600] [k=2]
# Apelat de: ruleaza_zilnic.py
import sys, os, json, numpy as np, pandas as pd, h3
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

s2, s3, geo, out = sys.argv[1:5]
TAU0 = float(sys.argv[5]) if len(sys.argv) > 5 else 300
W = float(sys.argv[6]) if len(sys.argv) > 6 else 600
K = int(sys.argv[7]) if len(sys.argv) > 7 else 2
os.makedirs(out, exist_ok=True)
d = pd.read_csv(os.path.join(s2, "avion_hex_banda.csv"))
e = pd.read_csv(os.path.join(s2, "episoade.csv"))
# coroborare: alte >=K avioane distincte cu episoade suprapuse (+-W s) in hexagon sau vecini
e = e.reset_index(drop=True)
byhex = {hx: g for hx, g in e.groupby("hex")}
cor = np.zeros(len(e), int)
for i, r in e.iterrows():
    vec = [byhex[x] for x in h3.grid_disk(r.hex, 1) if x in byhex]
    c = pd.concat(vec)
    c = c[(c.avion != r.avion) & (c.start <= r.sfarsit + W) & (c.sfarsit >= r.start - W)]
    cor[i] = c.avion.nunique()
e["alte_avioane"] = cor
e["coroborat"] = (cor >= K).astype(int)
e.to_csv(os.path.join(out, "episoade_coroborate.csv"), index=False)
# componente
x = (
    d.groupby(["hex", "banda"])
    .agg(
        avioane=("avion", "nunique"),
        tb=("t_bun_s", "sum"),
        td=("t_degradat_s", "sum"),
        pasi=("pasi", "sum"),
        salt=("salturi", "sum"),
    )
    .reset_index()
)
x["I"] = np.where(x.tb + x.td > 0, 1 - x.td / (x.tb + x.td), np.nan)
x["T"] = np.where(x.pasi > 0, 1 - x.salt / x.pasi, np.nan)
ref = e[e.cenzurat == 0].groupby(["hex", "banda"]).refacere_s.median().rename("refacere_mediana_s")
x = x.merge(ref, on=["hex", "banda"], how="left")
x["R"] = np.exp(-x.refacere_mediana_s.fillna(0) / TAU0)
ec = (
    e.groupby(["hex", "banda"])
    .agg(episoade=("coroborat", "size"), episoade_coroborate=("coroborat", "sum"))
    .reset_index()
)
x = x.merge(ec, on=["hex", "banda"], how="left").fillna({"episoade": 0, "episoade_coroborate": 0})
x["PRII"] = (x.I * x["T"] * x.R) ** (1 / 3)
x.loc[x.avioane < 10, "PRII"] = np.nan
# continente
G = json.load(open(geo, encoding="utf-8"))["features"]
polys = [shape(f["geometry"]) for f in G]
cont = [f["properties"]["CONTINENT"] for f in G]
tree = STRtree(polys)


def continent(hx):
    la, lo = h3.cell_to_latlng(hx)
    p = Point(lo, la)
    idx = tree.query(p, predicate="intersects")
    return cont[idx[0]] if len(idx) else "Ocean/mare"


uh = pd.DataFrame({"hex": x.hex.unique()})
uh["continent"] = uh.hex.map(continent)
x = x.merge(uh, on="hex")
x.to_csv(os.path.join(out, "prii_hex_banda.csv"), index=False)
# validare: PRII minim pe hexagon (toate benzile) vs GPSJam rosu
c = pd.read_csv(os.path.join(s3, "comparatie_gpsjam_A_orice_raport.csv"))[["hex", "clasa_gj"]]
hm = x.dropna(subset=["PRII"]).groupby("hex").PRII.min().reset_index().merge(c, on="hex")
y = (hm.clasa_gj == "rosu").values
s = 1 - hm.PRII.values


def auc(s, y):
    r = pd.Series(s).rank().values
    n1 = y.sum()
    n0 = len(y) - n1
    return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan


sum_ = dict(
    hex_banda=len(x),
    hex_banda_cu_PRII=int(x.PRII.notna().sum()),
    episoade=len(e),
    episoade_coroborate=int(e.coroborat.sum()),
    episoade_cenzurate=int(e.cenzurat.sum()),
    refacere_mediana_s=round(float(e[e.cenzurat == 0].refacere_s.median()), 1),
    prag_PRII_degradare=0.9,
    hex_validare=len(hm),
    rosii_gpsjam=int(y.sum()),
    AUC_PRII_vs_GPSJam=round(auc(s, y), 3),
    PRII_median_rosu=round(float(hm.PRII[y].median()), 3) if y.any() else None,
    PRII_median_nerosu=round(float(hm.PRII[~y].median()), 3),
)
print(json.dumps(sum_, indent=1))
json.dump(sum_, open(os.path.join(out, "sumar_prii.json"), "w"), indent=1)
print(
    x.dropna(subset=["PRII"]).groupby(["continent", "banda"]).PRII.agg(["count", "median", "min"]).round(3).to_string()
)
