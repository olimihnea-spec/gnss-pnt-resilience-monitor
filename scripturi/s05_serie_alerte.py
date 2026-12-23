# s05: adauga ziua in seria istorica (parquet) si calculeaza alertele fata de "normalul" fiecarei celule
#      (mediana si MAD pe ultimele 30 de zile anterioare). Utilizare: python -P s05_serie_alerte.py ZI dir_s04 dir_serie
# Apelat de: ruleaza_zilnic.py
import sys, os, json, numpy as np, pandas as pd

zi, s4, ser = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(ser, exist_ok=True)
x = pd.read_csv(os.path.join(s4, "prii_hex_banda.csv"))
x.insert(0, "zi", zi)
x = x[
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
    ]
]
f = os.path.join(ser, "prii_zilnic.parquet")
h = pd.read_parquet(f) if os.path.exists(f) else x.iloc[0:0]
h = pd.concat([h[h.zi != zi], x], ignore_index=True)
h.to_parquet(f, index=False)
zile = sorted(h.zi.unique())
ant = [z for z in zile if z < zi][-30:]
b = (
    h[h.zi.isin(ant)]
    .groupby(["hex", "banda"])
    .PRII.agg(mediana="median", mad=lambda s: (s - s.median()).abs().median(), zile="count")
    .reset_index()
)
a = x.merge(b, on=["hex", "banda"], how="left")
a["prag"] = a.mediana - np.maximum(3 * 1.4826 * a.mad.fillna(0), 0.05)
a["alerta"] = np.where(
    a.PRII.isna(),
    "date insuficiente",
    np.where(
        a.zile.fillna(0) < 7,
        np.where((a.PRII < 0.9) & (a.episoade_coroborate > 0), "degradare (istoric scurt)", "normal"),
        np.where((a.PRII < a.prag) & (a.episoade_coroborate > 0), "ALERTA: sub normalul zonei", "normal"),
    ),
)
a.to_csv(os.path.join(s4, "alerte.csv"), index=False)
print(
    json.dumps(
        {"zi": zi, "zile_in_serie": len(zile), "zile_pt_normal": len(ant), "alerte": a.alerta.value_counts().to_dict()},
        ensure_ascii=False,
    )
)
