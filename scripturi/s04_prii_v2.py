# s04 v2 (20 dec 2026): ca v1, plus
#  (a) avioane defecte excluse: degradate >=90% din timpul zilei (>=600 s observate) -> transponder/receptor propriu, nu zona;
#  (b) R doar din episoadele coroborate (>=K alte avioane, +-W s, hexagon+vecini) si numai daca celula are >=3 astfel de
#      episoade necenzurate; altfel R lipseste si PRII=(I*T)^(1/2);
#  (c) niveluri de confirmare: 0 fara episoade, 1 episod, 2 coroborat, 3 persistent (episoade coroborate in >=3 ore UTC distincte);
#  (d) registru de ipoteze respinse (celule pe care v1 le-ar fi marcat, dar v2 le explica altfel).
# Utilizare: python -P s04_prii_v2.py dir_s02 dir_s03 geojson_tari dir_iesire [tau0=300] [fereastra=600] [k=2]
# Apelat de: ruleaza_zilnic.py
import sys, os, json, numpy as np, pandas as pd, h3
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

s2, s3, geo, out = sys.argv[1:5]
TAU0 = float(sys.argv[5]) if len(sys.argv) > 5 else 300
W = float(sys.argv[6]) if len(sys.argv) > 6 else 600
K = int(sys.argv[7]) if len(sys.argv) > 7 else 2
FRAC_DEFECT, T_MIN_DEFECT, MIN_EP_R, ORE_PERS = 0.9, 600, 3, 3
os.makedirs(out, exist_ok=True)
d = pd.read_csv(os.path.join(s2, "avion_hex_banda.csv"))
e = pd.read_csv(os.path.join(s2, "episoade.csv"))
# (a) avioane defecte
av = d.groupby("avion").agg(tb=("t_bun_s", "sum"), td=("t_degradat_s", "sum"))
av["frac"] = av.td / (av.tb + av.td)
defecte = set(av[(av.frac >= FRAC_DEFECT) & (av.tb + av.td >= T_MIN_DEFECT)].index)
d = d[~d.avion.isin(defecte)]
e_def = e[e.avion.isin(defecte)]
e = e[~e.avion.isin(defecte)].reset_index(drop=True)
# coroborare
byhex = {hx: g for hx, g in e.groupby("hex")}
cor = np.zeros(len(e), int)
for i, r in e.iterrows():
    c = pd.concat([byhex[x] for x in h3.grid_disk(r.hex, 1) if x in byhex])
    c = c[(c.avion != r.avion) & (c.start <= r.sfarsit + W) & (c.sfarsit >= r.start - W)]
    cor[i] = c.avion.nunique()
e["alte_avioane"] = cor
e["coroborat"] = (cor >= K).astype(int)
e["ora"] = (e.start // 3600).astype(int)
e.to_csv(os.path.join(out, "episoade_coroborate.csv"), index=False)
# componente I, T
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
# (b) R din episoade coroborate necenzurate, minim MIN_EP_R
ec = (
    e[(e.coroborat == 1) & (e.cenzurat == 0)]
    .groupby(["hex", "banda"])
    .refacere_s.agg(refacere_mediana_s="median", n_ep_R="size")
    .reset_index()
)
x = x.merge(ec, on=["hex", "banda"], how="left")
x["n_ep_R"] = x.n_ep_R.fillna(0).astype(int)
x["R"] = np.where(x.n_ep_R >= MIN_EP_R, np.exp(-x.refacere_mediana_s / TAU0), np.nan)
# (c) niveluri de confirmare
g = (
    e.groupby(["hex", "banda"])
    .agg(episoade=("coroborat", "size"), episoade_coroborate=("coroborat", "sum"))
    .reset_index()
)
po = e[e.coroborat == 1].groupby(["hex", "banda"]).ora.nunique().rename("ore_coroborate").reset_index()
x = (
    x.merge(g, on=["hex", "banda"], how="left")
    .merge(po, on=["hex", "banda"], how="left")
    .fillna({"episoade": 0, "episoade_coroborate": 0, "ore_coroborate": 0})
)
x["nivel_confirmare"] = np.select(
    [x.ore_coroborate >= ORE_PERS, x.episoade_coroborate > 0, x.episoade > 0], [3, 2, 1], 0
)
x["PRII"] = np.where(x.R.notna(), (x.I * x["T"] * x.R) ** (1 / 3), (x.I * x["T"]) ** (1 / 2))
x.loc[x.avioane < 10, "PRII"] = np.nan
# continente
G = json.load(open(geo, encoding="utf-8"))["features"]
polys = [shape(f["geometry"]) for f in G]
cont = [f["properties"]["CONTINENT"] for f in G]
tree = STRtree(polys)


def continent(hx):
    la, lo = h3.cell_to_latlng(hx)
    idx = tree.query(Point(lo, la), predicate="intersects")
    return cont[idx[0]] if len(idx) else "Ocean/mare"


uh = pd.DataFrame({"hex": x.hex.unique()})
uh["continent"] = uh.hex.map(continent)
x = x.merge(uh, on="hex")
x.to_csv(os.path.join(out, "prii_hex_banda.csv"), index=False)
# (d) registru ipoteze respinse: celule cu episoade, dar fara dovada de zona
rr = []
for (hx, b), gg in e_def.groupby(["hex", "banda"]):
    rr.append((hx, b, "respins: degradare explicata de avion defect (>=90% din zi degradat)", gg.avion.nunique()))
nc = x[(x.episoade > 0) & (x.episoade_coroborate == 0) & x.PRII.notna()]
for r in nc.itertuples():
    rr.append((r.hex, r.banda, "respins: episoade necoroborate (un singur avion)", int(r.episoade)))
pd.DataFrame(rr, columns=["hex", "banda", "motiv", "n"]).to_csv(
    os.path.join(out, "registru_ipoteze_respinse.csv"), index=False
)
# validare GPSJam (AUC prin ranguri) + rata de alarma falsa pe zone curate (GPSJam verde)
c = pd.read_csv(os.path.join(s3, "comparatie_gpsjam_A_orice_raport.csv"))[["hex", "clasa_gj"]]
hm = x.dropna(subset=["PRII"]).groupby("hex").PRII.min().reset_index().merge(c, on="hex")
y = (hm.clasa_gj == "rosu").values
s = 1 - hm.PRII.values


def auc(s, y):
    r = pd.Series(s).rank().values
    n1 = y.sum()
    n0 = len(y) - n1
    return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan


v = hm[hm.clasa_gj == "verde"]
far = float((v.PRII < 0.9).mean())
sum_ = dict(
    versiune="v2",
    hex_banda=len(x),
    hex_banda_cu_PRII=int(x.PRII.notna().sum()),
    hex_banda_cu_R=int(x.R.notna().sum()),
    avioane_defecte_excluse=len(defecte),
    episoade=len(e),
    episoade_coroborate=int(e.coroborat.sum()),
    episoade_cenzurate=int(e.cenzurat.sum()),
    refacere_mediana_s=round(float(e[(e.cenzurat == 0) & (e.coroborat == 1)].refacere_s.median()), 1),
    prag_PRII_degradare=0.9,
    hex_validare=len(hm),
    rosii_gpsjam=int(y.sum()),
    AUC_PRII_vs_GPSJam=round(auc(s, y), 3),
    PRII_median_rosu=round(float(hm.PRII[y].median()), 3) if y.any() else None,
    PRII_median_nerosu=round(float(hm.PRII[~y].median()), 3),
    hex_verzi_gpsjam=len(v),
    alarma_falsa_zone_curate=round(far, 4),
    niveluri_confirmare={
        int(k): int(n) for k, n in x.dropna(subset=["PRII"]).nivel_confirmare.value_counts().sort_index().items()
    },
    ipoteze_respinse=len(rr),
)
print(json.dumps(sum_, indent=1))
json.dump(sum_, open(os.path.join(out, "sumar_prii.json"), "w"), indent=1)
