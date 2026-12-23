# Copie de rezerva zilnica a scripturilor pe discul C: al laptopului (platforma sta pe F:).
#
# Ce copiaza: toate fisierele .py ale platformei, configuratia statiilor (statii*.csv), README si rapoartele docs/*.md.
# Ce NU copiaza: date, jurnale, fisierul cu sarea de pseudonimizare AIS, tokenuri (nu sunt .py).
#
# Rezultat, in C:\Users\OLIVIU\Documents\BACKUP_PLATFORMA_GNSS\:
#   copii\scripturi_AAAA-LL-ZZ.zip   - o arhiva pe zi; se pastreaza ultimele 30
#   ultima\                          - ultima copie, despachetata, citibila direct
#   ultima\MANIFEST.csv              - fisier, dimensiune, amprenta SHA-256 (pentru a verifica integritatea)
#   REIA_DE_AICI.md                  - cum se reface platforma din copie
#
# Apelat de: studiu_teren/ruleaza_teren.py (zilnic). Se poate rula si manual: python s10_copie_scripturi.py

import datetime as dt
import glob
import hashlib
import os
import shutil
import zipfile

RADACINA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.environ.get("BACKUP_DEST", os.path.join(os.path.expanduser("~"), "Documents", "BACKUP_PLATFORMA_GNSS"))
PASTREAZA = 30
TIPARE = ["**/*.py", "**/statii*.csv", "README.md", "docs/*.md", ".gitignore"]
EXCLUSE = ("__pycache__", "date_brute", "rinex", "pozitii")

REIA = """# Cum reiei platforma din copia de rezerva

1. Copia cea mai recenta e in folderul `ultima/`; copii mai vechi sunt in `copii/` (una pe zi, ultimele 30).
2. Verifica integritatea: fiecare fisier are amprenta SHA-256 in `ultima/MANIFEST.csv`.
3. Codul public (app, scripturi, publicare) este si pe GitHub (depozitul platformei): `git clone`, apoi suprascrie
   doar fisierele locale lipsa (studiu_teren, studiu_model, studiu_ais) din `ultima/`.
4. Datele (RINEX, pozitii, rezultate) NU sunt in copie: se descarca din nou cu scripturile t01 (statii EPN/IGS),
   s01 (ADS-B) si ais_zilnic.py (AIS). Fisierul cu sarea de pseudonimizare AIS nu se copiaza intentionat;
   daca se pierde, a01 creeaza unul nou (pseudonimele noi nu se mai potrivesc cu cele vechi).
5. Harta lantului zilnic: docs/HARTA_SCRIPTURI.md.
"""


def fisiere():
    gasite = set()
    for tipar in TIPARE:
        for f in glob.glob(os.path.join(RADACINA, tipar), recursive=True):
            rel = os.path.relpath(f, RADACINA)
            if os.path.isfile(f) and not any(x in rel.split(os.sep) for x in EXCLUSE):
                gasite.add(rel)
    return sorted(gasite)


def sha256(cale):
    with open(cale, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


if __name__ == "__main__":
    lista = fisiere()
    os.makedirs(os.path.join(DEST, "copii"), exist_ok=True)
    arhiva = os.path.join(DEST, "copii", f"scripturi_{dt.date.today()}.zip")
    with zipfile.ZipFile(arhiva + ".part", "w", zipfile.ZIP_DEFLATED) as z:
        for rel in lista:
            z.write(os.path.join(RADACINA, rel), rel)
    os.replace(arhiva + ".part", arhiva)  # arhiva apare doar daca s-a scris complet

    ultima = os.path.join(DEST, "ultima")
    nou = ultima + "_nou"
    shutil.rmtree(nou, ignore_errors=True)
    with zipfile.ZipFile(arhiva) as z:
        z.extractall(nou)
    with open(os.path.join(nou, "MANIFEST.csv"), "w", encoding="utf-8") as f:
        f.write("fisier,octeti,sha256\n")
        for rel in lista:
            f.write(f"{rel},{os.path.getsize(os.path.join(nou, rel))},{sha256(os.path.join(nou, rel))}\n")
    shutil.rmtree(ultima, ignore_errors=True)  # se inlocuieste doar dupa ce copia noua e completa
    os.replace(nou, ultima)
    with open(os.path.join(DEST, "REIA_DE_AICI.md"), "w", encoding="utf-8") as f:
        f.write(REIA)

    for vechi in sorted(glob.glob(os.path.join(DEST, "copii", "scripturi_*.zip")))[:-PASTREAZA]:
        os.remove(vechi)  # doar arhivele de copie mai vechi de 30 de zile
    print(f"copie: {len(lista)} fisiere -> {arhiva} ({os.path.getsize(arhiva) // 1024} KB)")
