# Rezumat agregat pe zona: avioane in zbor, NIC/NACp scazut, gpsOkBefore (fara identificare avioane)
# Apelat de: manual sau sarcina Windows (vezi docs/HARTA_SCRIPTURI.md)
import json, glob, os, sys, collections

for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    ac = d.get("aircraft", [])
    zb = [a for a in ac if a.get("alt_baro") != "ground" and "lat" in a]
    low = [a for a in zb if a.get("nic") is not None and a["nic"] < 7]
    lowp = [a for a in zb if a.get("nac_p") is not None and a["nac_p"] < 8]
    gps = [a for a in ac if "gpsOkBefore" in a]
    print(
        os.path.basename(f)[:-5].ljust(18),
        "total",
        len(ac),
        "in zbor",
        len(zb),
        "NIC<7",
        len(low),
        "NACp<8",
        len(lowp),
        "gpsOkBefore",
        len(gps),
        "NIC:",
        dict(collections.Counter(a.get("nic") for a in zb)),
        "lat/lon NIC<7:",
        [(round(a["lat"], 1), round(a["lon"], 1)) for a in low],
    )
