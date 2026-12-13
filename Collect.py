import urllib.request, urllib.parse, json, time, csv, os, sys
from datetime import datetime, timezone

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
TOPICS = {
    "gold": "gold price", "oil": "crude oil", "natgas": "natural gas",
    "fed": "Federal Reserve", "dollar": "US dollar", "euro": "euro currency",
    "yen": "Japanese yen", "bitcoin": "bitcoin", "ethereum": "ethereum",
    "sp500": "S&P 500", "nasdaq": "Nasdaq", "dax": "DAX index",
    "ftse": "FTSE 100", "nikkei": "Nikkei", "china": "China economy",
    "inflation": "inflation", "recession": "recession", "stocks": "stock market",
}
for t in "AAPL MSFT TSLA NVDA AMZN GOOGL META NFLX AMD INTC JPM BAC XOM DIS BA KO PFE WMT V".split():
    TOPICS[t] = t

BUDGET = 600
start = time.time()
rows = []
fails = 0

def get(q):
    p = urllib.parse.urlencode({"query": q, "mode": "TimelineTone", "format": "json", "timespan": "24h"})
    u = "https://api.gdeltproject.org/api/v2/doc/doc?" + p
    r = urllib.request.Request(u, headers={"User-Agent": UA})
    with urllib.request.urlopen(r, timeout=15) as f:
        return json.loads(f.read().decode("utf-8", "replace"))

for name, q in TOPICS.items():
    if time.time() - start > BUDGET:
        print("time budget reached, stopping", flush=True)
        break
    try:
        d = get(q)
        data = d["timeline"][0]["data"]
        v = [x["value"] for x in data]
        if v:
            last = v[-4:]
            rows.append([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), name,
                         round(sum(last) / len(last), 3), round(sum(v) / len(v), 3), len(v)])
            print("ok", name, len(v), flush=True)
        else:
            print("empty", name, flush=True)
    except Exception as e:
        fails += 1
        print("fail", name, type(e).__name__, str(e)[:80], flush=True)
        if fails >= 5 and not rows:
            print("5 failures and no data: GDELT not reachable from here", flush=True)
            sys.exit(1)
    time.sleep(6)

new = not os.path.exists("tone.csv")
with open("tone.csv", "a", newline="") as f:
    w = csv.writer(f)
    if new:
        w.writerow(["utc", "topic", "tone_1h", "tone_24h", "points"])
    w.writerows(rows)
print("saved", len(rows), "rows", flush=True)
