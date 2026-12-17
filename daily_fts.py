# Back-fill missed Form 4 filings using SEC full-text search (efts),
# used because the SEC daily-index files return 403 from GitHub.
import os, json, time, csv, datetime as dt
import smart_money as sm

DAYS = int(os.environ.get("DAYS", "2"))
seen = open(sm.SEEN).read().split() if os.path.exists(sm.SEEN) else []
ss = set(seen)
new = {}
today = dt.date.today()

for i in range(DAYS, -1, -1):
    d = today - dt.timedelta(days=i)
    if d.weekday() > 4:
        continue
    frm = 0
    while frm < 10000:
        u = ("https://efts.sec.gov/LATEST/search-index?forms=4&startdt=%s&enddt=%s&from=%d"
             % (d, d, frm))
        try:
            js = json.loads(sm.get(u))
        except Exception as e:
            print("fts fail", d, frm, e)
            break
        hh = js.get("hits", {})
        hits = hh.get("hits", [])
        for h in hits:
            s = h.get("_source", {})
            acc = s.get("adsh") or h.get("_id", "").split(":")[0]
            if s.get("form") != "4" or not acc or acc in ss or acc in new:
                continue
            ciks = s.get("ciks") or []
            if not ciks:
                continue
            cik = str(int(ciks[0]))
            folder = "https://www.sec.gov/Archives/edgar/data/%s/%s" % (cik, acc.replace("-", ""))
            new[acc] = (folder, (s.get("file_date") or str(d)) + "T00:00:00")
        tot = hh.get("total", {}).get("value", 0)
        frm += 100
        if not hits or frm >= tot:
            break
        time.sleep(0.15)
    print(d, "missed filings found so far:", len(new))

print("checking", len(new), "missed filings")
rows, errors, done = [], 0, 0


def save():
    global rows
    if rows:
        first = not os.path.exists(sm.OUT)
        with open(sm.OUT, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=sm.FIELDS)
            if first:
                w.writeheader()
            w.writerows(rows)
    with open(sm.SEEN, "w") as f:
        f.write("\n".join(seen[-60000:]))
    rows = []


added = 0
for acc, (folder, filed) in new.items():
    try:
        r = sm.parse_filing(acc, folder, filed)
        rows += r
        added += len(r)
        seen.append(acc)
    except Exception:
        errors += 1
    done += 1
    time.sleep(0.12)
    if done % 300 == 0:
        save()
        print("progress", done, "of", len(new), "| buys", added, "| errors", errors)

save()
print("fts back-fill: checked", done, "| insider buys added:", added, "| errors:", errors)
