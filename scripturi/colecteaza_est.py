# Colecteaza 4 runde (la 30 s) de la adsb.fi pt. 3 puncte din estul Romaniei; salveaza JSON brut
# Apelat de: manual sau sarcina Windows (vezi docs/HARTA_SCRIPTURI.md)
import urllib.request, time, json, sys, os

out = sys.argv[1]
P = {"Suceava_N": (47.9, 26.3), "Iasi_E": (47.2, 27.8), "Galati_Tulcea": (45.3, 28.6)}
for r in range(4):
    for k, (la, lo) in P.items():
        u = f"https://opendata.adsb.fi/api/v2/lat/{la}/lon/{lo}/dist/100"
        try:
            d = urllib.request.urlopen(
                urllib.request.Request(u, headers={"User-Agent": "research-test"}), timeout=40
            ).read()
            open(os.path.join(out, f"{k}_r{r}.json"), "wb").write(d)
            print(k, r, len(d))
        except Exception as e:
            print(k, r, "EROARE", e)
        time.sleep(2)
    if r < 3:
        time.sleep(30)
