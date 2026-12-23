# s06: export mic pentru aplicatia web (doar celulele cu degradare + sumare) si, optional, stergerea arhivei brute
# Utilizare: python -P s06_export_publicare.py ZI dir_rezultate_zi dir_publicare [dir_arhiva_de_sters]
# Apelat de: ruleaza_zilnic.py
import sys, os, json, shutil, pandas as pd

zi, r, pub = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(os.path.join(pub, "zile"), exist_ok=True)
a = pd.read_csv(os.path.join(r, "s04", "alerte.csv"))
a = a[(a.PRII < 0.999) | (a.alerta.str.startswith("ALERTA")) | (a.alerta.str.startswith("degradare"))]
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
        "refacere_mediana_s",
        "alerta",
    ]
].round(4).to_parquet(os.path.join(pub, "zile", f"{zi}.parquet"), index=False)
s = json.load(open(os.path.join(r, "s04", "sumar_prii.json")))
g = pd.read_csv(os.path.join(r, "s03", "sumar_comparatie_gpsjam.csv"), index_col=0).loc["A_orice_raport"].to_dict()
x = pd.read_csv(os.path.join(r, "s04", "alerte.csv"))
cont = (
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
sumar = {"zi": zi, **s, "gpsjam": g, "continente": cont, "alerte": x.alerta.value_counts().to_dict()}
json.dump(
    sumar,
    open(os.path.join(pub, "zile", f"{zi}_sumar.json"), "w", encoding="utf-8"),
    ensure_ascii=False,
    indent=1,
    default=float,
)
idx = os.path.join(pub, "index_zile.json")
z = json.load(open(idx)) if os.path.exists(idx) else []
json.dump(sorted(set(z + [zi])), open(idx, "w"))
if len(sys.argv) > 4 and os.path.isdir(sys.argv[4]):
    shutil.rmtree(sys.argv[4])
    print("arhiva bruta stearsa")
print("export", zi, len(a), "celule")
