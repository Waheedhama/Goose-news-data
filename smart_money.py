# smart_money.py - Golden Goose Smart Money collector
# SEC Form 4 open-market insider BUYS only. Read-only research data. No keys.
import urllib.request, json, csv, os, time, re
import xml.etree.ElementTree as ET

UA = "GoldenGoose research Waheedhama@users.noreply.github.com"
OUT = "smart_money.csv"
SEEN = "smart_money_seen.txt"
PAGES = 4  # 4 x 100 newest Form 4 filings per run
FIELDS = ["filed_utc", "ticker", "company", "insider", "role", "trade_date",
          "shares", "price", "value_usd", "plan_10b5_1", "accession", "source"]
ATOM = {"a": "http://www.w3.org/2005/Atom"}

def get(url):
    time.sleep(0.15)  # stay well under the SEC limit of 10 requests per second
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def val(node, path):
    x = node.find(path)
    return (x.text or "").strip() if x is not None and x.text else ""

def is_true(v):
    return v.lower() in ("1", "true")

def latest_filings():
    found = {}
    for p in range(PAGES):
        url = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=4"
               "&owner=include&count=100&start=%d&output=atom" % (p * 100))
        try:  # ROBUST_20261217: one failed page no longer loses the others
            root = ET.fromstring(get(url))
        except Exception as _e:
            print("page", p, "failed:", _e)
            continue
        for e in root.findall("a:entry", ATOM):
            link = e.find("a:link", ATOM).get("href")
            m = re.search(r"/(\d{10}-\d{2}-\d{6})-index", link)
            if m:
                found[m.group(1)] = (link.rsplit("/", 1)[0], e.findtext("a:updated", "", ATOM))
    return found

def role_of(doc):
    r = doc.find("reportingOwner/reportingOwnerRelationship")
    if r is None:
        return ""
    parts = []
    if is_true(val(r, "isDirector")): parts.append("Director")
    if is_true(val(r, "isOfficer")): parts.append(val(r, "officerTitle") or "Officer")
    if is_true(val(r, "isTenPercentOwner")): parts.append("10% owner")
    if is_true(val(r, "isOther")): parts.append("Other")
    return "; ".join(parts)

def parse_filing(acc, folder, filed):
    idx = json.loads(get(folder + "/index.json"))
    names = [i["name"] for i in idx["directory"]["item"] if i["name"].lower().endswith(".xml")]
    for name in names:
        doc = ET.fromstring(get(folder + "/" + name))
        if doc.tag != "ownershipDocument":
            continue
        rows = []
        for t in doc.findall("nonDerivativeTable/nonDerivativeTransaction"):
            if val(t, "transactionCoding/transactionCode") != "P":
                continue  # P = open-market purchase only
            if val(t, "transactionAmounts/transactionAcquiredDisposedCode/value") != "A":
                continue
            try:
                shares = float(val(t, "transactionAmounts/transactionShares/value") or 0)
                price = float(val(t, "transactionAmounts/transactionPricePerShare/value") or 0)
            except ValueError:
                continue
            rows.append({
                "filed_utc": filed,
                "ticker": val(doc, "issuer/issuerTradingSymbol").upper(),
                "company": val(doc, "issuer/issuerName"),
                "insider": val(doc, "reportingOwner/reportingOwnerId/rptOwnerName"),
                "role": role_of(doc),
                "trade_date": val(t, "transactionDate/value"),
                "shares": round(shares),
                "price": round(price, 4),
                "value_usd": round(shares * price),
                "plan_10b5_1": "yes" if is_true(val(doc, "aff10b5One")) else "no",
                "accession": acc,
                "source": folder,
            })
        return rows
    return []

def main():
    seen = open(SEEN).read().split() if os.path.exists(SEEN) else []
    seen_set = set(seen)
    new = {a: v for a, v in latest_filings().items() if a not in seen_set}
    rows, errors = [], 0
    for acc, (folder, filed) in new.items():
        try:
            rows += parse_filing(acc, folder, filed)
            seen.append(acc)
        except Exception as e:
            errors += 1
            print("skip", acc, e)
    first = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if first:
            w.writeheader()
        w.writerows(rows)
    with open(SEEN, "w") as f:
        f.write("\n".join(seen[-20000:]))
    print("new filings checked:", len(new), "| insider buys found:", len(rows), "| errors:", errors)
    for r in sorted(rows, key=lambda r: -r["value_usd"])[:10]:
        print(" ", r["ticker"], r["insider"], r["role"], "$%s" % format(r["value_usd"], ","))

if __name__ == "__main__":
    main()
  
