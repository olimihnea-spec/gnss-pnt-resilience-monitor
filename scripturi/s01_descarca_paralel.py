# s01: descarca arhiva zilnica adsb.lol (prod) in bucati paralele cu curl -r, apoi le uneste
# Utilizare: python -I s01_descarca_paralel.py AAAA-LL-ZZ director_iesire [conexiuni]
# Apelat de: ruleaza_zilnic.py
import sys, os, subprocess, json, urllib.request, urllib.error, concurrent.futures as cf

zi, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 16
tag = f"v{zi.replace('-','.')}-planes-readsb-prod-0"
CH = 64 * 1024 * 1024
import time

for incercare in range(25):  # arhiva apare de obicei ~03:30 UTC, uneori mai tarziu: asteapta pana la 12 h
    try:
        rel = json.load(
            urllib.request.urlopen(
                f"https://api.github.com/repos/adsblol/globe_history_{zi[:4]}/releases/tags/{tag}", timeout=60
            )
        )
        break
    except urllib.error.HTTPError as e:
        if e.code != 404 or incercare == 24:
            raise
        print("arhiva inca nepublicata, astept 30 min", flush=True)
        time.sleep(1800)
os.makedirs(out, exist_ok=True)


def get(job):
    url, fn, a, b = job
    if os.path.exists(fn) and os.path.getsize(fn) == b - a + 1:
        return fn
    for _ in range(6):
        subprocess.run(["curl", "-sL", "--retry", "5", "-r", f"{a}-{b}", "-o", fn, url])
        if os.path.exists(fn) and os.path.getsize(fn) == b - a + 1:
            return fn
    raise RuntimeError("bucata esuata " + fn)


for asset in sorted(rel["assets"], key=lambda x: x["name"]):
    sz = asset["size"]
    dst = os.path.join(out, asset["name"])
    if os.path.exists(dst) and os.path.getsize(dst) == sz:
        print("exista", asset["name"])
        continue
    jobs = [
        (asset["browser_download_url"], f"{dst}.part{i:04d}", a, min(a + CH, sz) - 1)
        for i, a in enumerate(range(0, sz, CH))
    ]
    with cf.ThreadPoolExecutor(N) as ex:
        parts = list(ex.map(get, jobs))
    with open(dst, "wb") as w:
        for p in parts:
            w.write(open(p, "rb").read())
    assert os.path.getsize(dst) == sz
    for p in parts:
        os.remove(p)
    print("ok", asset["name"], sz, flush=True)
