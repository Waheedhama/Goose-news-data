import urllib.request, urllib.error, zipfile, io, csv, os, sys, time, re
from datetime import datetime, timezone, timedelta

# Reads GDELT's free 15-minute news files (no API, no rate limit).
UA = "Mozilla/5.0 (news-bot)"
BASE = "http://data.gdeltproject.org/gdeltv2/"

TOPICS = {
    "gold": ["gold"],
    "oil": ["crude", "oil price", "oil prices", "opec", "brent"],
    "natgas": ["natural gas", "lng"],
    "fed": ["federal reserve", "fomc", "powell"],
    "dollar": ["us dollar", "u s dollar", "dollar index", "greenback"],
    "euro": ["euro", "eurozone", "ecb"],
    "yen": ["yen", "bank of japan"],
    "bitcoin": ["bitcoin", "btc"],
    "ethereum": ["ethereum"],
    "sp500": ["s p 500", "sp500", "s and p 500"],
    "nasdaq": ["nasdaq"],
    "dax": ["dax"],
    "ftse": ["ftse"],
    "nikkei": ["nikkei"],
    "china": ["china economy", "chinese economy", "china s economy", "yuan", "pboc"],
    "inflation": ["inflation"],
    "recession": ["recession"],
    "stocks": ["stock market", "stockmarket", "wall street"],
    "AAPL": ["apple"], "MSFT": ["microsoft"], "TSLA": ["tesla"],
    "NVDA": ["nvidia"], "AMZN": ["amazon"], "GOOGL": ["google", "alphabet"],
    "META": ["meta platforms", "facebook", "zuckerberg"], "NFLX": ["netflix"],
    "AMD": ["amd", "advanced micro devices"], "INTC": ["intel"],
    "JPM": ["jpmorgan", "jp morgan"], "BAC": ["bank of america"],
    "XOM": ["exxon", "exxonmobil"], "DIS": ["disney"], "BA": ["boeing"],
    "KO": ["coca cola"], "PFE": ["pfizer"], "WMT": ["walmart"],
    "V": ["visa inc", "visa mastercard", "mastercard visa"],
}

def norm(s):
    return " " + re.sub(r"[^a-z0-9]+", " ", s.lower()).strip() + " "

KEYS = {n: [norm(k) for k in ks] for n, ks in TOPICS.items()}

def fetch(url):
    for attempt in (1, 2, 3):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=90) as f:
                return f.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print("missing", url, flush=True)
                return None
            print("fail", url, "try", attempt, e, flush=True)
        except Exception as e:
            print("fail", url, "try", attempt, type(e).__name__, str(e)[:60], flush=True)
        time.sleep(10 * attempt)
    return None

txt = fetch(BASE + "lastupdate.txt")
if not txt:
    print("could not read lastupdate.txt", flush=True)
    sys.exit(1)
gkg = [l.split()[-1] for l in txt.decode().splitlines() if l.strip().endswith(".gkg.csv.zip")]
if not gkg:
    print("no gkg file listed", flush=True)
    sys.exit(1)
t0 = datetime.strptime(gkg[0].rsplit("/", 1)[1][:14], "%Y%m%d%H%M%S")

sums = {n: 0.0 for n in TOPICS}
counts = {n: 0 for n in TOPICS}
files_ok = 0
for i in range(4):
    ts = (t0 - timedelta(minutes=15 * i)).strftime("%Y%m%d%H%M%S")
    b = fetch(BASE + ts + ".gkg.csv.zip")
    if not b:
        continue
    try:
        z = zipfile.ZipFile(io.BytesIO(b))
        f = io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8", errors="replace")
        n_lines = 0
        for line in f:
            p = line.split("\t")
            if len(p) < 24:
                continue
            try:
                tone = float(p[15].split(",")[0])
            except ValueError:
                continue
            hay = norm(" ".join((p[4], p[7], p[11], p[13], p[23])))
            n_lines += 1
            for n, ks in KEYS.items():
                if any(k in hay for k in ks):
                    sums[n] += tone
                    counts[n] += 1
        files_ok += 1
        print("ok file", ts, n_lines, "articles", flush=True)
    except Exception as e:
        print("bad file", ts, type(e).__name__, str(e)[:60], flush=True)

if files_ok == 0:
    print("no news files could be read", flush=True)
    sys.exit(1)

now = datetime.now(timezone.utc).replace(tzinfo=None)
history = {n: [] for n in TOPICS}
if os.path.exists("tone.csv"):
    with open("tone.csv", newline="") as f:
        for r in csv.DictReader(f):
            try:
                t = datetime.strptime(r["utc"], "%Y-%m-%d %H:%M")
                if now - t <= timedelta(hours=24) and r["topic"] in history:
                    history[r["topic"]].append(float(r["tone_1h"]))
            except (KeyError, ValueError):
                pass

rows = []
stamp = now.strftime("%Y-%m-%d %H:%M")
for n in TOPICS:
    if counts[n] == 0:
        print("empty", n, flush=True)
        continue
    t1 = sums[n] / counts[n]
    h = history[n] + [t1]
    rows.append([stamp, n, round(t1, 3), round(sum(h) / len(h), 3), counts[n]])
    print("ok", n, counts[n], "articles", flush=True)

if rows:
    new = not os.path.exists("tone.csv")
    with open("tone.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["utc", "topic", "tone_1h", "tone_24h", "points"])
        w.writerows(rows)
print("saved", len(rows), "rows", flush=True)
if not rows:
    sys.exit(1)
