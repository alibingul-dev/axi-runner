"""Probe public Continental-Europe grid-frequency endpoints, then record one for N minutes.
Turkey is synchronous with Continental Europe, so this frequency is Turkey's frequency too."""
import json, re, sys, time, datetime as dt, urllib.request, ssl, os
CANDS = [
  ("netzfrequenz.info", "https://www.netzfrequenz.info/json/act.json"),
  ("netzfrequenzmessung.de", "https://www.netzfrequenzmessung.de:9081/frequenz02.xml"),
  ("mainsfrequency.com", "https://www.mainsfrequency.com/api.php"),
  ("swissgrid", "https://www.swissgrid.ch/bin/services/frequency"),
]
UA = {"User-Agent": "Mozilla/5.0 (power-analytics frequency study)"}
def get(url, t=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=t, context=ssl.create_default_context()) as r:
        return r.read(4000).decode("utf-8", "replace")
def parse(txt):
    for m in re.finditer(r"(4[89]|5[01])[.,]\d{2,4}", txt):
        v = float(m.group(0).replace(",", "."))
        if 49.0 < v < 51.0: return v
    return None
os.makedirs("data/freq", exist_ok=True)
report = []
src = None
for name, url in CANDS:
    try:
        txt = get(url); v = parse(txt)
        report.append(f"{name} | {url} | ok | value={v} | sample={txt[:160]!r}")
        if v is not None and src is None: src = (name, url)
    except Exception as e:
        report.append(f"{name} | {url} | FAIL | {type(e).__name__}: {e}")
stamp = dt.datetime.utcnow().strftime("%Y-%m-%d_%H%M")
open(f"data/freq/probe_{stamp}.txt", "w").write("\n".join(report) + f"\nchosen={src}\n")
print("\n".join(report)); print("chosen", src)
if not src: sys.exit(0)
minutes = int(os.environ.get("MINUTES", "60"))
end = time.time() + minutes * 60
out = f"data/freq/freq_{src[0]}_{stamp}UTC.csv"
with open(out, "w") as f:
    f.write("utc_time,frequency_hz,source\n")
    last = None
    while time.time() < end:
        t0 = time.time()
        try:
            v = parse(get(src[1], 5))
            if v is not None:
                f.write(f"{dt.datetime.utcnow().isoformat(timespec='seconds')}Z,{v},{src[0]}\n"); f.flush()
        except Exception:
            pass
        time.sleep(max(0, 1.0 - (time.time() - t0)))
print("wrote", out)
