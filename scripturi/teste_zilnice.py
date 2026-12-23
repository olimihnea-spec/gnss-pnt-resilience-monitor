# Teste zilnice mici, rulate inainte de publicare (cateva secunde, fara internet).
#
# Ce verifica:
#   1. regulile becurilor (s08_alarme.py) pe date sintetice: galben, rosu, retrospectiv, candidat respins;
#   2. masca la sol pentru Haifa 10.12.2026 da aceleasi 604 minute ca analiza manuala (sare testul daca RINEX lipseste);
#   3. caracteristicile pe 10 minute (md01) au formatul asteptat;
#   4. fisierele publicate nu contin identificatori (avioane, nave) si se citesc corect.
#
# Apelat de: studiu_teren/ruleaza_teren.py, inainte de git add. Daca un test pica, nu se publica datele (doar starea sistemului).
# Iesire: jurnal_teste/ultimul.json  (ok, run_date, tests[{name, ok, detail}])
# Utilizare: python teste_zilnice.py

import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback

import numpy as np
import pandas as pd

RADACINA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RADACINA, "publicare")
AZI = dt.date.today()
rezultate = []


def test(nume):
    """Decorator: ruleaza functia, noteaza ok / pica / sarit."""

    def inveleste(functie):
        try:
            detaliu = functie()
            rezultate.append(dict(name=nume, ok=True, detail=detaliu or "ok"))
        except Exception:
            rezultate.append(dict(name=nume, ok=False, detail=traceback.format_exc()[-400:]))
        return functie

    return inveleste


def ruleaza_alarme(director):
    """Ruleaza s08_alarme.py pe un director sintetic si intoarce nivelurile pe domenii."""
    script = os.path.join(RADACINA, "scripturi", "s08_alarme.py")
    subprocess.run([sys.executable, script, director], check=True, capture_output=True)
    with open(os.path.join(director, "alarme.json"), encoding="utf-8") as f:
        niveluri = {k: v["level"] for k, v in json.load(f)["domains"].items()}
    shutil.rmtree(director, ignore_errors=True)  # directorul sintetic temporar nu ramane pe disc
    return niveluri


def scrie_json(cale, obiect):
    os.makedirs(os.path.dirname(cale), exist_ok=True)
    with open(cale, "w", encoding="utf-8") as f:
        json.dump(obiect, f)


def director_sintetic(rezultat_auto=None, status_auto="Automatic study", candidat=None, respins=False):
    """Construieste un director 'publicare' minim pentru testarea regulilor."""
    d = tempfile.mkdtemp(prefix="test_alarme_")
    for k in range(8, 0, -1):  # 8 zile ADS-B; ultima are un salt mare in Europa
        zi = str(AZI - dt.timedelta(days=k))
        n = 300 if k == 1 else 100
        scrie_json(
            os.path.join(d, "zile", f"{zi}_sumar.json"),
            dict(zi=zi, continente=[dict(continent="Europe", celule_PRII_sub_0_9=n)]),
        )
    os.makedirs(os.path.join(d, "teren", "auto"))
    pd.DataFrame(columns=["statie", "data", "semnatura"]).to_csv(
        os.path.join(d, "teren", "t1_evenimente.csv"), index=False
    )
    ieri = str(AZI - dt.timedelta(days=1))
    if rezultat_auto:
        scrie_json(
            os.path.join(d, "teren", "auto", "x.json"),
            dict(station="TEST00XXX", date=ieri, result=rezultat_auto, status=status_auto),
        )
    if candidat:
        scrie_json(
            os.path.join(d, "model", "terestru_ultima.json"),
            dict(new_candidates_not_in_event_list=[f"TEST00XXX {ieri}"]),
        )
        if respins:
            pd.DataFrame([dict(statie="TEST00XXX", data=ieri, verdict="rejected", motiv="test")]).to_csv(
                os.path.join(d, "teren", "candidati_verificati.csv"), index=False
            )
    return d


@test("alarme: salt ADS-B -> galben; fara AIS -> gri")
def _():
    niv = ruleaza_alarme(director_sintetic())
    assert niv["aerial"] == "yellow", niv
    assert niv["maritime"] == "gray", niv


@test("alarme: asociere aer-sol recenta -> rosu")
def _():
    niv = ruleaza_alarme(director_sintetic(rezultat_auto="air-ground association (to test)"))
    assert niv["terrestrial"] == "red", niv


@test("alarme: analiza retrospectiva NU aprinde rosu")
def _():
    niv = ruleaza_alarme(
        director_sintetic(rezultat_auto="air-ground association (to test)", status_auto="Retrospective check")
    )
    assert niv["terrestrial"] != "red", niv


@test("alarme: candidat nou -> galben; candidat respins -> stins")
def _():
    assert ruleaza_alarme(director_sintetic(candidat=True))["terrestrial"] == "yellow"
    assert ruleaza_alarme(director_sintetic(candidat=True, respins=True))["terrestrial"] == "green"


@test("masca la sol Haifa 10.12.2026 = 604 minute")
def _():
    if not os.path.exists(os.path.join(RADACINA, "studiu_teren", "rinex", "344")):
        return "sarit: RINEX ziua 344 nu mai exista local"
    sys.path.insert(0, os.path.join(RADACINA, "studiu_teren", "scripturi"))
    from masca_sol import masca

    minute = int(masca("BSHM00ISR", 344)[0].sum())
    assert minute == 604, minute
    return f"{minute} minute"


@test("caracteristici pe 10 minute: format corect")
def _():
    sys.path.insert(0, os.path.join(RADACINA, "studiu_model"))
    from md01_caracteristici import CAR, carac

    t0 = pd.Timestamp("2026-12-01", tz="UTC").timestamp()
    rng = np.random.default_rng(0)
    n = 400
    P = pd.DataFrame(
        dict(
            av=rng.integers(0, 20, n).astype(str),
            t=t0 + rng.uniform(0, 600, n),
            dist_km=rng.uniform(0, 300, n),
            alt_ft=30000.0,
            nac=9.0,
            nic=8.0,
            lat=45 + rng.normal(0, 0.1, n),
            lon=25 + rng.normal(0, 0.1, n),
        )
    )
    C = carac(P, t0, [0])
    assert set(CAR) <= set(C.columns), C.columns
    assert len(C) == 1


@test("publicare: fara identificatori, fisiere citibile")
def _():
    interzise = {"av", "icao", "icao24", "mmsi", "callsign", "flight", "registration", "imo", "shipname"}
    for f in glob.glob(os.path.join(PUB, "**", "*.parquet"), recursive=True):
        coloane = {c.lower() for c in pd.read_parquet(f).columns}
        assert not coloane & interzise, (f, coloane & interzise)
    for f in glob.glob(os.path.join(PUB, "**", "*.json"), recursive=True):
        with open(f, encoding="utf-8") as h:
            text = h.read()
        json.loads(text)
        assert "gmail" not in text.lower(), f
    ids = [
        e["id"] for e in json.load(open(os.path.join(PUB, "jurnal", "constatari.json"), encoding="utf-8"))["entries"]
    ]
    assert len(ids) == len(set(ids)), "ID-uri duplicate in jurnal"


@test("pre-inregistrarea M4: codul inghetat nu s-a schimbat (SHA-256)")
def _():
    import hashlib
    import re

    text = open(os.path.join(PUB, "metoda", "04_preregistration_M4.md"), encoding="utf-8").read()
    perechi = re.findall(r"\| ([0-9a-f]{64}) \| `([^`]+)` \|", text)
    assert len(perechi) == 5, len(perechi)
    schimbate = [f for h, f in perechi if hashlib.sha256(open(os.path.join(RADACINA, f), "rb").read()).hexdigest() != h]
    assert not schimbate, f"fisiere inghetate modificate: {schimbate}"
    return f"{len(perechi)} fisiere neschimbate"


if __name__ == "__main__":
    ok = all(r["ok"] for r in rezultate)
    os.makedirs(os.path.join(RADACINA, "jurnal_teste"), exist_ok=True)
    with open(os.path.join(RADACINA, "jurnal_teste", "ultimul.json"), "w", encoding="utf-8") as f:
        json.dump(dict(ok=ok, run_date=str(AZI), tests=rezultate), f, ensure_ascii=False, indent=1)
    for r in rezultate:
        print("OK  " if r["ok"] else "PICA", r["name"], "-", str(r["detail"])[:200])
    sys.exit(0 if ok else 1)
