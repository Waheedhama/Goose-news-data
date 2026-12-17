# Back-fill Form 4 insider buys company-by-company, for the US shares we can trade.
# Uses the SEC per-company page (cgi-bin), which works from GitHub,
# because daily-index and full-text search return 403 there.
import os, re, json, time, csv, datetime as dt
import smart_money as sm

DAYS = int(os.environ.get("DAYS", "2"))
since = (dt.date.today() - dt.timedelta(days=DAYS)).isoformat()

tick = [t.strip().upper() for t in open("our_tickers.txt") if t.strip()]
cikmap = {}
for v in json.load(open("sec_tickers.json")).values():
    cikmap[str(v["ticker"]).upper()] = int(v["cik_str"])

seen = open(sm.SEEN).read().split() if os.path.exists(sm.SEEN) else []
ss = set(seen)
new = {}
fails = 0
EREG = re.compile(r"<entry>(.*?)</entry>", re.S)
HREG = re.compile(r"/Archives/edgar/data/(\d+)/(\d{18})/(\d{10}-\d{2}-\d{6})-index")
DREG = re.compile(r"<filing-date>(\d{4}-\d\d-\d\d)")
UREG = re.compile(r"<updated>(\d{4}-\d\d-\d\d)")

for n, t in enumerate(tick, 1):
    cik = cikmap.get(t)
    if not cik:
        continue
    u = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=%d"
         "&type=4&dateb=&owner=include&count=40&output=atom" % cik)
    try:
        txt = sm.get(u)
    except Exception as e:
        fails += 1
        if fails <= 3:
            print("company fail", t, e)
        continue
    for e in EREG.findall(txt):
        m = HREG.search(e)
        if not m:
            continue
        d = DREG.search(e) or UREG.search(e)
        fd = d.group(1) if d else ""
        if fd and fd < since:
            continue
        acc = m.group(3)
        if acc in ss or acc in new:
            continue
        folder = "https://www.sec.gov/Archives/edgar/data/%s/%s" % (m.group(1), m.group(2))
        new[acc] = (folder, (fd or since) + "T00:00:00")
    time.sleep(0.12)
    if n % 100 == 0:
        print("companies", n, "of", len(tick), "| missed filings", len(new), "| fails", fails)

print("companies done | missed filings to check:", len(new), "| fails", fails)
rows, errors, done, added = [], 0, 0, 0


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
    if done % 200 == 0:
        save()
        print("progress", done, "of", len(new), "| buys", added, "| errors", errors)

save()
print("company back-fill: checked", done, "| insider buys added:", added, "| errors:", errors)
