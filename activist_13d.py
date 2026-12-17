# activist_13d.py - new 13D filings (someone now owns 5%+ of a company) from the SEC live feed.
# Appends to activist_13d.csv. Records only; never trades.
import os, re, csv, json, urllib.request

UA = os.environ["SEC_UA"]
OUT = "activist_13d.csv"
cols = ["filed", "form", "ticker", "company", "cik", "accession", "link"]

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read().decode("utf-8", "replace")

tick = {}
try:
    for v in json.load(open("sec_tickers.json")).values():
        tick[int(v["cik_str"])] = v["ticker"]
except Exception:
    pass

seen = set()
if os.path.exists(OUT):
    seen = {r["accession"] for r in csv.DictReader(open(OUT))}

new = []
for form in ("SCHEDULE 13D", "SC 13D", "SCHEDULE 13G", "SC 13G"):
    xml = get("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=" + form.replace(" ", "+") + "&count=100&output=atom")
    for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        title = re.search(r"<title>(.*?)</title>", e, re.S)
        if not title or "(Subject)" not in title.group(1):
            continue
        t = title.group(1)
        m = re.match(r"\s*(.+?) - (.+?) \((\d+)\) \(Subject\)", t)
        acc = re.search(r"accession-number=([\d-]+)", e)
        link = re.search(r'<link[^>]*href="([^"]+)"', e)
        upd = re.search(r"<updated>(.*?)</updated>", e)
        if not m or not acc or acc.group(1) in seen:
            continue
        cik = int(m.group(3))
        seen.add(acc.group(1))
        new.append({"filed": upd.group(1) if upd else "", "form": m.group(1), "ticker": tick.get(cik, ""),
                    "company": m.group(2), "cik": cik, "accession": acc.group(1), "link": link.group(1) if link else ""})

if new:
    first = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if first:
            w.writeheader()
        w.writerows(new)
print("13D new:", len(new))
for r in new[:10]:
    print(r["filed"], r["form"], r["ticker"] or "-", r["company"])
