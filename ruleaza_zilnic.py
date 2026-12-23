# Orchestrator zilnic: s01 descarcare -> GPSJam -> s02 -> s03 -> s04 -> s05 -> s06 -> s07 (raport Claude)
# Utilizare: python -P ruleaza_zilnic.py [AAAA-LL-ZZ] [--pastreaza-arhiva] [--fara-raport] [--publica]
# Fara data: recupereaza in ordine toate zilele nepublicate din ultimele 7 (cel mai devreme PRIMA_ZI), pana la ieri (UTC).
# Ruleaza fara ferestre (pornit cu pythonw.exe din Planificator; copiii primesc CREATE_NO_WINDOW). Jurnal: jurnal/AAAA-LL-ZZ.log
# Apelat de: scripturi/harta_scripturi.py, studiu_teren/scripturi/m05_puncte_statii.py
import sys, os, subprocess, datetime as dt, time

R = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(R, "scripturi")
pub = os.path.join(R, "publicare")
PRIMA_ZI = "2026-12-16"
FEREASTRA = 7
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
exe = sys.executable
if os.path.basename(exe).lower() == "pythonw.exe":
    exe = os.path.join(os.path.dirname(exe), "python.exe")  # copiii: consola ascunsa
PY = [exe, "-P"]


class Esec(Exception):
    pass


def ruleaza(cmd, **kw):
    return subprocess.run(cmd, cwd=R, creationflags=NOWIN, **kw)


def proceseaza(zi):
    brut = os.path.join(R, "date_brute_adsblol", zi)
    rez = os.path.join(R, "rezultate", zi)
    gj = os.path.join(R, "date_brute_gpsjam", f"{zi}-h3_4.csv")
    os.makedirs(os.path.join(R, "jurnal"), exist_ok=True)
    log = open(os.path.join(R, "jurnal", f"{zi}.log"), "a", encoding="utf-8")

    def pas(nume, cmd):
        t = time.time()
        log.write(f"== {nume} {dt.datetime.now():%H:%M:%S}\n")
        log.flush()
        r = ruleaza(cmd, stdout=log, stderr=subprocess.STDOUT)
        log.write(f"-- {nume} cod {r.returncode} in {round(time.time()-t)} s\n")
        log.flush()
        if r.returncode:
            raise Esec(f"EROARE la {nume} - vezi jurnal/{zi}.log")
        print("ok", zi, nume, round(time.time() - t), "s", flush=True)

    try:
        pas("s01 descarcare adsb.lol", PY + [os.path.join(S, "s01_descarca_paralel.py"), zi, brut, "16"])
        os.makedirs(os.path.dirname(gj), exist_ok=True)
        pas(
            "GPSJam",
            ["curl", "-s", "--compressed", "--retry", "5", "-f", "-o", gj, f"https://gpsjam.org/data/{zi}-h3_4.csv"],
        )
        pas("s02 extragere", PY + [os.path.join(S, "s02_extrage_puncte.py"), brut, rez, "8"])
        try:  # T1 pas 1: puncte aeriene la <= 300 km de statii (doar local, retentie 21 zile); o eroare aici nu opreste PRII
            pas(
                "m05 puncte statii (T1 automat)",
                PY + [os.path.join(R, "studiu_teren", "scripturi", "m05_puncte_statii.py"), brut, zi],
            )
        except Esec as e:
            log.write(f"(m05 T1, ignorat) {e}\n")
            log.flush()
        pas("s03 GPSJam", PY + [os.path.join(S, "s03_hex_gpsjam.py"), rez, gj, os.path.join(rez, "s03")])
        pas(
            "s04 PRII",
            PY
            + [
                os.path.join(S, "s04_prii.py"),
                rez,
                os.path.join(rez, "s03"),
                os.path.join(R, "date_referinta", "ne_110m_admin_0_countries.geojson"),
                os.path.join(rez, "s04"),
            ],
        )
        try:  # PRII v2: calcul separat (rezultate/ZI/s04_v2), nu alimenteaza publicarea; o eroare aici nu opreste rularea
            pas(
                "s04 v2 PRII (separat)",
                PY
                + [
                    os.path.join(S, "s04_prii_v2.py"),
                    rez,
                    os.path.join(rez, "s03"),
                    os.path.join(R, "date_referinta", "ne_110m_admin_0_countries.geojson"),
                    os.path.join(rez, "s04_v2"),
                ],
            )
            zz = sorted(
                z
                for z in os.listdir(os.path.join(R, "rezultate"))
                if z >= PRIMA_ZI and os.path.exists(os.path.join(R, "rezultate", z, "s04_v2", "prii_hex_banda.csv"))
            )
            pas(
                "s04c comparatie v1-v2",
                PY + [os.path.join(S, "s04c_compara_v1_v2.py"), os.path.join(R, "rezultate")] + zz,
            )
            pas("s06b export v2 (separat)", PY + [os.path.join(S, "s06b_export_v2.py"), zi, rez, pub])
        except Esec as e:
            log.write(f"(v2 separat, ignorat) {e}\n")
            log.flush()
        pas(
            "s05 serie si alerte",
            PY
            + [os.path.join(S, "s05_serie_alerte.py"), zi, os.path.join(rez, "s04"), os.path.join(R, "serie_istorica")],
        )
        pas(
            "s06 export",
            PY
            + [os.path.join(S, "s06_export_publicare.py"), zi, rez, pub]
            + ([] if "--pastreaza-arhiva" in sys.argv else [brut]),
        )
        if "--fara-raport" not in sys.argv:
            pas("s07 raport", PY + [os.path.join(S, "s07_raport_claude.py"), zi, pub, "en"])
        if "--publica" in sys.argv:
            try:
                pas("s08 alarme", PY + [os.path.join(S, "s08_alarme.py"), pub])
            except Esec as e:
                log.write(f"(alarme, ignorat) {e}\n")
                log.flush()
            pas("git add", ["git", "add", "publicare"])
            if ruleaza(["git", "diff", "--cached", "--quiet"]).returncode:
                pas("git commit", ["git", "commit", "-m", f"Daily export {zi}"])
                pas("git push", ["git", "push"])
        log.write(f"GATA {zi}\n")
        print("GATA", zi, flush=True)
        return True
    except Esec as e:
        log.write(f"{e}\n")
        print(e, flush=True)
        return False
    finally:
        log.close()


arg = [a for a in sys.argv[1:] if not a.startswith("--")]
if arg:
    zile = arg
else:
    ieri = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    cand = [(ieri - dt.timedelta(days=k)).isoformat() for k in range(FEREASTRA - 1, -1, -1)]
    zile = [z for z in cand if z >= PRIMA_ZI and not os.path.exists(os.path.join(pub, "zile", f"{z}.parquet"))]
    print("zile de procesat:", zile or "niciuna", flush=True)
rez = [proceseaza(z) for z in zile]
sys.exit(0 if all(rez) else 1)
