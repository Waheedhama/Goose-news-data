# news_tone.py - READ-ONLY news tone for Golden Goose V6.
# Reads tone.csv from GitHub (Goose-news-data). Never places or changes trades.
# If anything fails it returns None, so it can never crash the bot.
import urllib.request, csv, io, os, time
from datetime import datetime, timezone

URL = "https://raw.githubusercontent.com/Waheedhama/Goose-news-data/main/tone.csv"
CACHE = "news_tone_cache.csv"
MAX_CACHE_AGE = 15 * 60      # re-download at most every 15 minutes
MAX_DATA_AGE_MIN = 180       # tone older than 3 hours counts as stale

# Instrument name (lower case, contains) -> news topic. First match wins.
RULES = [
    ("bitcoin cash", None),
    ("xau", "gold"), ("gold", "gold"),
    ("btc", "bitcoin"), ("bitcoin", "bitcoin"),
    ("eth", "ethereum"),
    ("wti", "oil"), ("brent", "oil"), ("crude", "oil"), ("oil", "oil"),
    ("natural gas", "natgas"), ("natgas", "natgas"),
    ("us 500", "sp500"), ("spx", "sp500"), ("s&p", "sp500"),
    ("us tech", "nasdaq"), ("nas100", "nasdaq"), ("nasdaq", "nasdaq"),
    ("germany", "dax"), ("dax", "dax"),
    ("uk 100", "ftse"), ("ftse", "ftse"),
    ("japan 225", "nikkei"), ("nikkei", "nikkei"),
    ("jpy", "yen"), ("eur", "euro"),
    ("apple", "AAPL"), ("aapl", "AAPL"), ("microsoft", "MSFT"), ("msft", "MSFT"),
    ("tesla", "TSLA"), ("tsla", "TSLA"), ("nvidia", "NVDA"), ("nvda", "NVDA"),
    ("amazon", "AMZN"), ("amzn", "AMZN"), ("alphabet", "GOOGL"), ("google", "GOOGL"),
    ("meta platforms", "META"), ("facebook", "META"), ("netflix", "NFLX"), ("nflx", "NFLX"),
    ("advanced micro", "AMD"), ("intel", "INTC"), ("jpmorgan", "JPM"),
    ("bank of america", "BAC"), ("exxon", "XOM"), ("disney", "DIS"),
    ("boeing", "BA"), ("coca", "KO"), ("pfizer", "PFE"), ("walmart", "WMT"),
]

def topic_for(symbol):
    s = str(symbol).lower()
    for key, topic in RULES:
        if key in s:
            return topic
    return None

def _load_text():
    fresh = os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < MAX_CACHE_AGE
    if not fresh:
        try:
            r = urllib.request.Request(URL, headers={"User-Agent": "golden-goose"})
            with urllib.request.urlopen(r, timeout=15) as f:
                text = f.read().decode("utf-8", "replace")
            if text.startswith("utc,"):
                with open(CACHE, "w") as f:
                    f.write(text)
                return text
        except Exception as e:
            print("[news] download failed, using cache:", type(e).__name__)
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            return f.read()
    return None

def latest():
    """Return {topic: {tone_1h, tone_24h, articles, age_min}} or {}."""
    try:
        text = _load_text()
        if not text:
            return {}
        out = {}
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for r in csv.DictReader(io.StringIO(text)):
            try:
                t = datetime.strptime(r["utc"], "%Y-%m-%d %H:%M")
                out[r["topic"]] = {
                    "tone_1h": float(r["tone_1h"]),
                    "tone_24h": float(r["tone_24h"]),
                    "articles": int(float(r["points"])),
                    "age_min": int((now - t).total_seconds() // 60),
                }
            except (KeyError, ValueError):
                pass
        return out
    except Exception as e:
        print("[news] error:", type(e).__name__)
        return {}

def tone_for(symbol, data=None):
    """News tone for one instrument, or None if unknown / stale / failed."""
    topic = topic_for(symbol)
    if not topic:
        return None
    d = (data if data is not None else latest()).get(topic)
    if not d or d["age_min"] > MAX_DATA_AGE_MIN:
        return None
    return dict(d, topic=topic)

if __name__ == "__main__":
    data = latest()
    if not data:
        print("no news data")
    else:
        newest = min(v["age_min"] for v in data.values())
        print("news topics:", len(data), "| newest data", newest, "min old")
        for k in sorted(data):
            v = data[k]
            print(f"{k:10} 1h {v['tone_1h']:+.2f}  24h {v['tone_24h']:+.2f}  articles {v['articles']}  age {v['age_min']}m")
        print("--- test symbols ---")
        for s in ["XAU/USD", "BTC/USD", "Ethereum", "Bitcoin Cash", "Solana"]:
            print(s, "->", tone_for(s, data))
