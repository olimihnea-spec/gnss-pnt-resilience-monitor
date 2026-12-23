# s06b: export separat al PRII v2 (experimental) pentru aplicatie: publicare/v2/zile/ZI.parquet + ZI_sumar.json + index,
#       plus tabelul de comparatie v1-v2. Nu atinge exportul v1. Utilizare: python -P s06b_export_v2.py ZI dir_rezultate_zi dir_publicare
# Apelat de: ruleaza_zilnic.py
import sys, os, json, shutil, pandas as pd

zi, r, pub = sys.argv[1:4]
o = os.path.join(pub, "v2")
os.makedirs(os.path.join(o, "zile"), exist_ok=True)
x = pd.read_csv(os.path.join(r, "s04_v2", "prii_hex_banda.csv"))
a = x[
    ((x.PRII < 0.999) | (x.nivel_confirmare >= 1)) & (x.avioane >= 10)
]  # protectia datelor: fara celule cu putine avioane
a.insert(0, "zi", zi)
a[
    [
        "zi",
        "hex",
        "banda",
        "continent",
        "avioane",
        "I",
        "T",
        "R",
        "PRII",
        "episoade",
        "episoade_coroborate",
        "ore_coroborate",
        "nivel_confirmare",
        "n_ep_R",
        "refacere_mediana_s",
    ]
].round(4).to_parquet(os.path.join(o, "zile", f"{zi}.parquet"), index=False)
s = json.load(open(os.path.join(r, "s04_v2", "sumar_prii.json")))
s["continente"] = (
    x.dropna(subset=["PRII"])
    .groupby("continent")
    .agg(
        celule=("PRII", "size"),
        PRII_median=("PRII", "median"),
        celule_PRII_sub_0_9=("PRII", lambda v: int((v < 0.9).sum())),
    )
    .round(3)
    .reset_index()
    .to_dict("records")
)
json.dump(
    {"zi": zi, **s},
    open(os.path.join(o, "zile", f"{zi}_sumar.json"), "w", encoding="utf-8"),
    ensure_ascii=False,
    indent=1,
    default=float,
)
idx = os.path.join(o, "index_zile.json")
z = json.load(open(idx)) if os.path.exists(idx) else []
json.dump(sorted(set(z + [zi])), open(idx, "w"))
c = os.path.join(os.path.dirname(r), "comparatie_v1_v2.csv")
if os.path.exists(c):
    shutil.copy(c, os.path.join(o, "comparatie_v1_v2.csv"))
print("export v2", zi, len(a), "celule")
