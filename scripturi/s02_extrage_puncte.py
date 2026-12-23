# s02: citeste arhiva zilnica adsb.lol (parti .tar.aa/.ab inlantuite) si scrie, pe avion x hexagon x banda:
#      rapoarte bune/degradate, timp bun/degradat, pasi, salturi imposibile; plus episoadele de degradare.
# Utilizare: python -I s02_extrage_puncte.py director_arhiva director_iesire [prag_nacp=8]
# Apelat de: ruleaza_zilnic.py, studiu_teren/scripturi/m01_puncte_zona.py, studiu_teren/scripturi/m05_puncte_statii.py
import sys, os, glob, tarfile, gzip, json, math, hashlib, csv, time
import multiprocessing as mp
import h3

SRC_OK = ("adsb_icao", "adsb_icao_nt")


def banda(a):
    return "B1_sub10k" if a < 10000 else ("B2_10-25k" if a <= 25000 else "B3_peste25k")


def hav(la1, lo1, la2, lo2):
    r = math.radians
    d = math.sin(r(la2 - la1) / 2) ** 2 + math.cos(r(la1)) * math.cos(r(la2)) * math.sin(r(lo2 - lo1) / 2) ** 2
    return 2 * 3440.065 * math.asin(min(1, math.sqrt(d)))  # mile marine


class Lant:
    def __init__(s, fs):
        s.fs = [open(f, "rb") for f in fs]
        s.i = 0

    def read(s, n=-1):
        out = b""
        while s.i < len(s.fs) and (n < 0 or len(out) < n):
            c = s.fs[s.i].read(-1 if n < 0 else n - len(out))
            if not c:
                s.i += 1
            else:
                out += c
        return out


def proceseaza(args):
    data, PR = args
    d = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
    j = json.loads(d)
    ic = hashlib.sha1(j["icao"].encode()).hexdigest()[:10]
    t0 = j["timestamp"]
    tr = j["trace"]
    agg = {}
    eps = []
    det = None
    tdet = -1e9
    prev = None
    ep = None
    pts = []
    for p in tr:
        if isinstance(p[8], dict):
            det = p[8]
            tdet = p[0]
        if p[3] == "ground" or p[3] is None or p[1] is None or p[6] & 1 or p[9] not in SRC_OK:
            prev = None
            continue
        nac = det.get("nac_p") if det and p[0] - tdet <= 60 else None
        nic = det.get("nic") if det and p[0] - tdet <= 60 else None
        pts.append((t0 + p[0], p[1], p[2], p[3], p[4], nac, nic))
    for k, (t, la, lo, al, gs, nac, nic) in enumerate(pts):
        hx = h3.latlng_to_cell(la, lo, 4)
        b = banda(al)
        key = (hx, b)
        a = agg.setdefault(key, [0, 0, 0.0, 0.0, 0, 0, 0])  # nbun,nrau,tbun,trau,pasi,salturi,nnic_rau
        dt = min(pts[k + 1][0] - t, 60) if k + 1 < len(pts) else 0
        if nac is not None:
            if nac < PR:
                a[1] += 1
                a[3] += dt
            else:
                a[0] += 1
                a[2] += dt
        if nic is not None and nic < 7:
            a[6] += 1
        if k > 0:
            tp, lap, lop, _, gsp, _, _ = pts[k - 1]
            dd = t - tp
            if 0 < dd <= 60:
                a[4] += 1
                v = hav(lap, lop, la, lo) / dd * 3600
                g = max(gs or 0, gsp or 0)
                if g > 0 and v > 1.5 * g + 100:
                    a[5] += 1
        # episoade de degradare (NACp sub prag); un gol > 300 s inchide episodul ca cenzurat (refacere neobservata)
        if ep and k > 0 and t - pts[k - 1][0] > 300:
            eps.append(ep)
            ep = None
        rau = nac is not None and nac < PR
        if rau:
            if ep is None or t - ep["ultim"] > 60:
                if ep:
                    eps.append(ep)
                ep = {
                    "start": t,
                    "ultim": t,
                    "hex": hx,
                    "banda": b,
                    "lat": round(la, 3),
                    "lon": round(lo, 3),
                    "refacere": None,
                    "bun_de_la": None,
                }
            else:
                ep["ultim"] = t
                ep["bun_de_la"] = None
        elif ep and ep["refacere"] is None and nac is not None:
            if ep["bun_de_la"] is None:
                ep["bun_de_la"] = t
            if t - ep["bun_de_la"] >= 60:
                ep["refacere"] = ep["bun_de_la"] - ep["start"]
    if ep:
        eps.append(ep)
    rows = [(ic, hx, b, *v) for (hx, b), v in agg.items()]
    erows = [
        (
            ic,
            e["start"],
            e["ultim"],
            e["refacere"] if e["refacere"] is not None else "",
            int(e["refacere"] is None),
            e["hex"],
            e["banda"],
            e["lat"],
            e["lon"],
        )
        for e in eps
    ]
    return rows, erows


def membri(fs, PR):
    with tarfile.open(fileobj=Lant(fs), mode="r|") as tf:
        for m in tf:
            if m.isfile() and "/trace_full_" in m.name:
                yield (tf.extractfile(m).read(), PR)


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    PR = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    fs = sorted(glob.glob(os.path.join(src, "*.tar.a?"))) or sorted(glob.glob(os.path.join(src, "*.tar")))
    os.makedirs(out, exist_ok=True)
    t = time.time()
    n = 0
    with open(os.path.join(out, "avion_hex_banda.csv"), "w", newline="") as f1, open(
        os.path.join(out, "episoade.csv"), "w", newline=""
    ) as f2, mp.Pool(4) as pool:
        w1 = csv.writer(f1)
        w2 = csv.writer(f2)
        w1.writerow(
            ["avion", "hex", "banda", "n_bun", "n_degradat", "t_bun_s", "t_degradat_s", "pasi", "salturi", "n_nic_sub7"]
        )
        w2.writerow(["avion", "start", "sfarsit", "refacere_s", "cenzurat", "hex", "banda", "lat", "lon"])
        for rows, erows in pool.imap_unordered(proceseaza, membri(fs, PR), chunksize=64):
            w1.writerows(rows)
            w2.writerows(erows)
            n += 1
            if n % 20000 == 0:
                print("avioane", n, round(time.time() - t), "s", flush=True)
    print("GATA avioane", n, "timp", round(time.time() - t), "s")
