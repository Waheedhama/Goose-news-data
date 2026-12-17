# daily_index.py - complete Form 4 coverage from SEC daily index files (catches anything the live feed missed)
# DAYS=n looks back n calendar days. Reuses smart_money.py's filing reader, CSV and seen-list.
import os, re, time, csv, datetime as dt
import smart_money as sm
DAYS = int(os.environ.get("DAYS", "2"))
MAX = int(os.environ.get("MAX", "25000"))
seen = open(sm.SEEN).read().split() if os.path.exists(sm.SEEN) else []
seen_set = set(seen)
new = {}
today = dt.datetime.utcnow().date()
for k in range(DAYS, -1, -1):
    d = today - dt.timedelta(days=k)
    if d.weekday() >= 5:
        continue
    url = "https://www.sec.gov/Archives/edgar/daily-index/%d/QTR%d/form.%s.idx" % (d.year, (d.month - 1) // 3 + 1, d.strftime("%Y%m%d"))
    try:
        txt = sm.get(url)
    except Exception as e:
        print("no index for", d, "-", e)
        continue
    if isinstance(txt, bytes):
        txt = txt.decode("latin-1")
    n0 = len(new)
    for line in txt.splitlines():
        if not line.startswith("4 "):
            continue  # form 4 only (not 4/A)
        m = re.search(r"edgar/data/(\d+)/(\d{10}-\d{2}-\d{6})\.txt", line)
        if not m:
            continue
        cik, acc = m.group(1), m.group(2)
        if acc in seen_set or acc in new:
            continue
        new[acc] = ("https://www.sec.gov/Archives/edgar/data/%s/%s" % (cik, acc.replace("-", "")), d.isoformat() + "T00:00:00")
    print(d, "missed filings:", len(new) - n0)
    time.sleep(0.2)
items = list(new.items())[:MAX]
print("checking", len(items), "missed filings")
rows, errors = [], 0
for i, (acc, (folder, filed)) in enumerate(items):
    try:
        rows += sm.parse_filing(acc, folder, filed)
        seen.append(acc)
    except Exception as e:
        errors += 1
    time.sleep(0.15)
    if i and i % 500 == 0:
        print("  progress", i, "| buys so far", len(rows))
first = not os.path.exists(sm.OUT)
with open(sm.OUT, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=sm.FIELDS)
    if first:
        w.writeheader()
    w.writerows(rows)
with open(sm.SEEN, "w") as f:
    f.write("\n".join(seen[-60000:]))
print("daily index: checked", len(items), "| insider buys added:", len(rows), "| errors:", errors)
for r in sorted(rows, key=lambda r: -r["value_usd"])[:15]:
    print(" ", r["trade_date"], r["ticker"], r["insider"], r["role"], "$%s" % format(r["value_usd"], ","))
