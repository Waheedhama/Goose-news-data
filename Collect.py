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

BUDGET = 1000
start = time.time()
rows = []
bad_in_row = 0

def get(q):
    p = urllib.parse.urlencode({"query": q, "mode": "TimelineTone", "format": "json", "timespan": "24h"})
    u = "https://api.gdeltproject.org/api/v2/doc/doc?" + p
    r = urllib.request.Request(u, headers={"User-Agent": UA})
    with urllib.request.urlopen(r, timeout=20) as f:
        return json.loads(f.read().decode("utf-8", "replace"))

items = list(TOPICS.items())
k = datetime.now(timezone.utc).hour % len(items)
items = items[k:] + items[:k]

for name, q in items:
    if time.time() - start > BUDGET:
        print("time budget reached, stopping", flush=True)
        break
    got = False
    for attempt in (1, 2, 3):
        try:
            d = get(q)
            data = d["timeline"][0]["data"]
            v = [x["value"] for x in data]
            if v:
                last = v[-4:]
                rows.append([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), name,
                             round(sum(last) / len(last), 3), round(sum(v) / len(v), 3), len(v)])
                print("ok", name, len(v), "try", attempt, flush=True)
            else:
                print("empty", name, flush=True)
            got = True
            break
        except Exception as e:
            print("fail", name, "try", attempt, type(e).__name__, str(e)[:60], flush=True)
            if attempt < 3:
                time.sleep(30 * attempt)
    bad_in_row = 0 if got else bad_in_row + 1
    if bad_in_row >= 6:
        print("6 topics in a row failed: GDELT is refusing us, stopping", flush=True)
        break
    time.sleep(8)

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
