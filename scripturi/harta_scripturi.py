# Harta lantului de scripturi: cine ruleaza, in ce ordine, cine pe cine apeleaza.
#
# Ce face:
#   1. citeste primul rand de comentariu (scopul) al fiecarui script .py;
#   2. gaseste apelantii: fisierele care pomenesc numele scriptului;
#   3. scrie docs/HARTA_SCRIPTURI.md (local);
#   4. adauga in scripturile care nu au deja un rand "# Apelat de: ..." (doar comentariu, logica neschimbata).
#
# Apelat de: manual, dupa orice schimbare de structura (python harta_scripturi.py).
# Iesire: docs/HARTA_SCRIPTURI.md

import glob
import os
import re

RADACINA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SARCINI = [  # sarcinile programate in Windows (Task Scheduler)
    ("07:00", "Platforma GNSS ADS-B zilnic", "ruleaza_zilnic.py"),
    ("08:30", "Studiu AIS zilnic (separat)", "studiu_ais/ais_zilnic.py"),
    ("09:30", "Studiu teren T1 zilnic (statii EPN)", "studiu_teren/ruleaza_teren.py"),
]


def scripturi():
    toate = glob.glob(os.path.join(RADACINA, "**", "*.py"), recursive=True)
    return sorted(os.path.relpath(f, RADACINA).replace(os.sep, "/") for f in toate if "__pycache__" not in f)


def citeste(rel):
    with open(os.path.join(RADACINA, rel), encoding="utf-8") as f:
        return f.read()


def scop(text):
    for rand in text.splitlines():
        if rand.startswith("#") and len(rand.strip("# ")) > 3:
            return rand.lstrip("# ").strip()
    return ""


def apelanti(rel, toate, texte):
    nume = os.path.basename(rel)
    baza = nume[:-3]
    gasiti = []
    for alt in toate:
        if alt == rel:
            continue
        t = texte[alt]
        if nume in t or re.search(rf"^\s*(from|import)\s+{re.escape(baza)}\b", t, flags=re.M):
            gasiti.append(alt)
    return gasiti


def ordinea_pasilor(orchestrator, toate, texte):
    """Scripturile pomenite de un orchestrator, in ordinea in care apar in el."""
    t = texte[orchestrator]
    pozitii = []
    for rel in toate:
        i = t.find(os.path.basename(rel))
        if i >= 0 and rel != orchestrator:
            pozitii.append((i, rel))
    return [rel for _, rel in sorted(pozitii)]


if __name__ == "__main__":
    toate = scripturi()
    texte = {rel: citeste(rel) for rel in toate}
    harta = {rel: apelanti(rel, toate, texte) for rel in toate}

    linii = ["# Harta scripturilor platformei GNSS (generata automat de scripturi/harta_scripturi.py)", ""]
    linii += ["## Lantul zilnic (sarcini Windows)", ""]
    for ora, nume, orch in SARCINI:
        linii.append(f"### {ora} - {nume}: `{orch}`")
        linii.append("")
        for k, rel in enumerate(ordinea_pasilor(orch, toate, texte), 1):
            linii.append(f"{k}. `{rel}` - {scop(texte[rel])}")
        linii.append("")
    linii += ["## Toate scripturile", "", "| Script | Ce face | Apelat de |", "|---|---|---|"]
    for rel in toate:
        cine = ", ".join(f"`{a}`" for a in harta[rel]) or "manual / sarcina Windows"
        linii.append(f"| `{rel}` | {scop(texte[rel]).replace('|', '/')} | {cine} |")
    linii += ["", "Copie de rezerva zilnica a scripturilor: C:\\Users\\OLIVIU\\Documents\\BACKUP_PLATFORMA_GNSS (vezi REIA_DE_AICI.md)."]
    os.makedirs(os.path.join(RADACINA, "docs"), exist_ok=True)
    with open(os.path.join(RADACINA, "docs", "HARTA_SCRIPTURI.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linii) + "\n")

    adaugate = 0
    for rel in toate:
        t = texte[rel]
        if "Apelat de" in t:
            continue
        cine = ", ".join(harta[rel]) or "manual sau sarcina Windows (vezi docs/HARTA_SCRIPTURI.md)"
        randuri = t.split("\n")
        k = 0
        while k < len(randuri) and randuri[k].startswith("#"):
            k += 1  # dupa blocul de comentarii de la inceput
        randuri.insert(k, f"# Apelat de: {cine}")
        with open(os.path.join(RADACINA, rel), "w", encoding="utf-8") as f:
            f.write("\n".join(randuri))
        adaugate += 1
    print(f"{len(toate)} scripturi; harta scrisa; rand 'Apelat de' adaugat in {adaugate}")
