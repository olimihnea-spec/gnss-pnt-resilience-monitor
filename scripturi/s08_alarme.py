# Starea alarmelor pe domenii (aerian, maritim, terestru), din fisierele deja publicate. Doar agregate; fara atribuire.
# Niveluri: gray (fara date recente / linie de baza in constructie), green, yellow (un singur indicator iese din normal),
# red (doua surse independente sunt de acord: studiul automat aer-sol gaseste asociere pe o zi recenta, nu retrospectiva).
# Utilizare: python s08_alarme.py [director_publicare]   Iesire: <publicare>/alarme.json
# Apelat de: ruleaza_zilnic.py, scripturi/teste_zilnice.py, studiu_teren/ruleaza_teren.py
import os, sys, glob, json, datetime as dt, numpy as np, pandas as pd

PUB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "publicare")
AZI = dt.date.today()
RECENT = 3
ORD = ["gray", "green", "yellow", "red"]
recent = lambda z: (AZI - dt.date.fromisoformat(str(z)[:10])).days <= RECENT


def rez(level, reason, day=None):
    return dict(level=level, reason=reason, data_day=day)


def model(n):
    p = os.path.join(PUB, "model", n)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def aerian():
    fs = sorted(glob.glob(os.path.join(PUB, "zile", "*_sumar.json")))
    if not fs:
        return rez("gray", "No ADS-B data yet.")
    S = [json.load(open(f, encoding="utf-8")) for f in fs]
    z = S[-1]["zi"]
    if not recent(z):
        return rez("gray", f"Latest ADS-B day {z} is older than {RECENT} days.", z)
    if len(S) < 4:
        return rez("gray", "Baseline still building (fewer than 3 earlier days).", z)
    cnt = lambda s: {c["continent"]: c["celule_PRII_sub_0_9"] for c in s.get("continente", [])}
    ult, prev = cnt(S[-1]), [cnt(s) for s in S[-8:-1]]
    sus = []
    for c, n in ult.items():
        m = float(np.median([p.get(c, 0) for p in prev]))
        if n > max(1.5 * m, m + 30):
            sus.append(f"{c}: {n} cells with PRII < 0.9 (7-day median {m:.0f})")
    return (
        rez("yellow", "More degraded cells than usual: " + "; ".join(sus), z)
        if sus
        else rez("green", "Degraded cells within the usual range of the previous 7 days.", z)
    )


def maritim():
    fs = sorted(glob.glob(os.path.join(PUB, "ais", "ais_sumar_*.json")))
    if not fs:
        return rez("gray", "No AIS data yet.")
    S = [json.load(open(f, encoding="utf-8")) for f in fs]
    z = S[-1]["zi"]
    if not recent(z):
        return rez("gray", f"Latest AIS day {z} is older than {RECENT} days (AIS pilot collected 16-20 Dec 2026).", z)
    if len(S) < 4:
        return rez("gray", "Baseline still building (fewer than 3 earlier days).", z)
    n = S[-1]["hex_ora_cu_salt_coroborat"]
    m = float(np.median([s["hex_ora_cu_salt_coroborat"] for s in S[-8:-1]]))
    M = model("maritim_ultima.json")
    if M.get("flag") and M.get("latest_day") == z:
        return rez(
            "yellow",
            f"Training model: {M['anomalous_cell_hours']} anomalous cell-hours ({100 * M['anomalous_share_latest_day']:.1f}%, calibrated 1%).",
            z,
        )
    return (
        rez("yellow", f"{n} cell-hours with corroborated position jumps (7-day median {m:.0f}).", z)
        if n >= max(2 * m, m + 5)
        else rez("green", "Corroborated position jumps within the usual range.", z)
    )


def terestru():
    p = os.path.join(PUB, "teren", "t1_evenimente.csv")
    E = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=["statie", "data", "semnatura"])
    A = [json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(PUB, "teren", "auto", "*.json"))]
    asoc = [
        a
        for a in A
        if a["result"].startswith("air-ground association") and "Retrospective" not in a["status"] and recent(a["date"])
    ]
    if asoc:
        return rez(
            "red",
            "Air and ground agree (automatic study, rule pre-registered): "
            + "; ".join(f"{a['station']} {a['date']}" for a in asoc),
            max(a["date"] for a in asoc),
        )
    L1 = E[E.semnatura.astype(str).str.startswith("doar L1") & E.data.map(recent)]
    pv = os.path.join(PUB, "teren", "candidati_verificati.csv")
    rev = set((pd.read_csv(pv).statie + " " + pd.read_csv(pv).data).tolist()) if os.path.exists(pv) else set()
    M = model("terestru_ultima.json")
    cand = [
        c for c in M.get("new_candidates_not_in_event_list", []) if recent(c.split()[-1]) and c not in rev
    ]  # candidatii verificati si respinsi nu mai aprind becul
    extra = (" Training model candidates (not in the rule-based list): " + "; ".join(cand) + ".") if cand else ""
    if len(L1):
        return rez(
            "yellow",
            "L1-only signal drop at ground stations: "
            + "; ".join(f"{r.statie} {r.data}" for r in L1.itertuples())
            + ". Air-ground study pending."
            + extra,
            str(L1.data.max()),
        )
    if cand:
        return rez(
            "yellow",
            "Training model flags unusual station-days:"
            + extra[len(" Training model candidates (not in the rule-based list):") :],
            max(c.split()[-1] for c in cand),
        )
    return rez(
        "green",
        f"No L1-only signature at the ground stations in the last {RECENT} days.",
        str(E.data.max()) if len(E) else None,
    )


D = {"aerial": aerian(), "maritime": maritim(), "terrestrial": terestru()}
out = dict(
    generated=str(AZI),
    recent_days=RECENT,
    overall=max((d["level"] for d in D.values()), key=ORD.index),
    domains=D,
    note="Daily, not real time: an alarm means an anomaly in the latest processed data. Red only when two independent sources agree. No source location; no attribution.",
)
json.dump(out, open(os.path.join(PUB, "alarme.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v["level"] for k, v in D.items()}), out["overall"])
