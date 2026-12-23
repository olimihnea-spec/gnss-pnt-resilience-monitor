# Starea sistemului (al patrulea bec, "System"): au rulat azi toate cele trei sarcini si sunt datele proaspete?
#
# Verifica:
#   - sarcina ADS-B (07:00): ultima zi procesata are cel mult 2 zile si jurnalul ei se termina cu GATA;
#   - sarcina AIS (08:30): jurnalul de azi se termina cu GATA;
#   - sarcina statii (09:30): niciun pas cu cod de eroare in jurnalul de azi;
#   - modelele, alarmele, testele si copia de rezerva au rulat azi.
# Sterge jurnalele (.log) mai vechi de 30 de zile din cele trei foldere de jurnal.
#
# Apelat de: studiu_teren/ruleaza_teren.py, ultimul pas inainte de git add.
# Iesire: publicare/sanatate.json  (generated, level green|yellow, checks[{name, ok, detail}])

import datetime as dt
import glob
import json
import os
import re
import time

RADACINA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(RADACINA, "publicare")
AZI = dt.date.today()
JURNALE = {
    "adsb": os.path.join(RADACINA, "jurnal"),
    "ais": os.path.join(RADACINA, "studiu_ais", "jurnal"),
    "statii": os.path.join(RADACINA, "studiu_teren", "jurnal"),
}
BACKUP = os.path.join(os.path.expanduser("~"), "Documents", "BACKUP_PLATFORMA_GNSS", "copii")
verificari = []


def verifica(nume, ok, detaliu):
    verificari.append(dict(name=nume, ok=bool(ok), detail=detaliu))


def citeste(cale):
    if not os.path.exists(cale):
        return ""
    with open(cale, encoding="utf-8", errors="replace") as f:
        return f.read()


def json_sigur(cale):
    try:
        with open(cale, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


# 1. ADS-B (07:00): ultima zi procesata si jurnalul ei
zile = json_sigur(os.path.join(PUB, "index_zile.json")) or []
ultima_zi = max(zile) if zile else None
proaspat = ultima_zi and (AZI - dt.date.fromisoformat(ultima_zi)).days <= 2
jurnal_adsb = citeste(os.path.join(JURNALE["adsb"], f"{ultima_zi}.log")) if ultima_zi else ""
verifica(
    "ADS-B daily run (07:00)",
    proaspat and "GATA" in jurnal_adsb,
    f"latest processed day {ultima_zi}; log finished: {'GATA' in jurnal_adsb}",
)

# 2. AIS (08:30)
jurnal_ais = citeste(os.path.join(JURNALE["ais"], f"ais_{AZI}.log"))
verifica(
    "AIS daily run (08:30)",
    "GATA" in jurnal_ais,
    "log of today finished" if "GATA" in jurnal_ais else "no finished log today",
)

# 3. Statii (09:30): pasii rulati pana acum, fara cod de eroare
jurnal_statii = citeste(os.path.join(JURNALE["statii"], f"{AZI}.log"))
erori = re.findall(r"^\S+ (\S+\.py).* cod [1-9]", jurnal_statii, flags=re.M)
verifica(
    "Ground stations run (09:30)",
    jurnal_statii and not erori,
    "all steps exit code 0" if jurnal_statii and not erori else f"failed steps: {erori or 'no log today'}",
)

# 4. Produse care trebuie sa fie de azi
for nume, cale, camp in [
    ("Aerial model", os.path.join(PUB, "model", "invatare_zilnica_ultima.json"), "run_date"),
    ("Maritime model", os.path.join(PUB, "model", "maritim_ultima.json"), "run_date"),
    ("Terrestrial model", os.path.join(PUB, "model", "terestru_ultima.json"), "run_date"),
    ("Alarm lamps", os.path.join(PUB, "alarme.json"), "generated"),
]:
    d = json_sigur(cale)
    verifica(
        nume,
        d.get(camp) == str(AZI) and d.get("status") != "error",
        f"last run {d.get(camp)}; status {str(d.get('status', ''))[:60]}",
    )

teste = json_sigur(os.path.join(RADACINA, "jurnal_teste", "ultimul.json"))
picate = [t["name"] for t in teste.get("tests", []) if not t["ok"]]
verifica(
    "Pre-publication tests",
    teste.get("run_date") == str(AZI) and teste.get("ok"),
    f"{len(teste.get('tests', []))} tests, failed: {picate or 'none'}",
)

copie = os.path.join(BACKUP, f"scripturi_{AZI}.zip")
verifica(
    "Script backup (local disk C:)",
    os.path.exists(copie),
    "backup of today present" if os.path.exists(copie) else "no backup today",
)

# 5. Curatenie: jurnale mai vechi de 30 de zile
limita = time.time() - 30 * 86400
sterse = 0
for folder in JURNALE.values():
    for f in glob.glob(os.path.join(folder, "*.log")):
        if os.path.getmtime(f) < limita:
            os.remove(f)
            sterse += 1

nivel = "green" if all(v["ok"] for v in verificari) else "yellow"
rezultat = dict(
    generated=str(AZI),
    level=nivel,
    checks=verificari,
    old_logs_removed=sterse,
    note="Daily self-check of the processing chain on the author's computer. It shows whether the automatic runs worked, not whether there is interference.",
)
with open(os.path.join(PUB, "sanatate.json"), "w", encoding="utf-8") as f:
    json.dump(rezultat, f, ensure_ascii=False, indent=1)
print(nivel, [v["name"] for v in verificari if not v["ok"]])
