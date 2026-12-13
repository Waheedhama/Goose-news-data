# patch_news.py - adds LOG-ONLY news tone to engine_lite.py (no trade changes).
# Makes backups first. Undoes itself if anything looks wrong.
import shutil, time, py_compile, sys, os

STAMP = time.strftime("%Y%m%d_%H%M%S")
ENGINE = "engine_lite.py"
NEWS = "news_tone.py"
MARK = "# NEWS-LOG-ONLY v1"

if not (os.path.exists(ENGINE) and os.path.exists(NEWS)):
    sys.exit("STOP: run this inside the golden_goose_v6 folder")

src = open(ENGINE).read()
if MARK in src:
    sys.exit("ALREADY PATCHED - nothing changed")

anchor = '            if getattr(CFG,"SCAN_ONLY",False):\n'
if src.count(anchor) != 1:
    sys.exit("STOP: anchor line found %d times (need 1) - nothing changed" % src.count(anchor))

block = (
    '            try:  ' + MARK + ' - log only, never changes trades\n'
    '                import news_tone as _nt\n'
    '                _tn = _nt.tone_for(s)\n'
    '                if _tn:\n'
    '                    print("  news", s, _tn["topic"], "1h", _tn["tone_1h"], "24h", _tn["tone_24h"], "articles", _tn["articles"])\n'
    '                import sqlite3 as _sl2, datetime as _dl2\n'
    '                _c2 = _sl2.connect("v6_paper.db")\n'
    '                _c2.execute("create table if not exists news_log(ts text,symbol text,side text,topic text,tone_1h real,tone_24h real,articles integer,age_min integer)")\n'
    '                _c2.execute("insert into news_log values (?,?,?,?,?,?,?,?)", (_dl2.datetime.now(_dl2.UTC).isoformat(), s, sig.side, _tn["topic"] if _tn else None, _tn["tone_1h"] if _tn else None, _tn["tone_24h"] if _tn else None, _tn["articles"] if _tn else None, _tn["age_min"] if _tn else None))\n'
    '                _c2.commit()\n'
    '                _c2.close()\n'
    '            except Exception as _e2:\n'
    '                print("[news] err", _e2)\n'
)

news = open(NEWS).read()
old1 = "    if not fresh:\n        try:\n"
new1 = ("    if not fresh and time.time() - _LAST_TRY[0] > MAX_CACHE_AGE:\n"
        "        _LAST_TRY[0] = time.time()\n        try:\n")
old2 = 'MAX_DATA_AGE_MIN = 180'
new2 = '_LAST_TRY = [0]\nMAX_DATA_AGE_MIN = 180'
if "_LAST_TRY" not in news:
    if news.count(old1) != 1 or news.count(old2) != 1:
        sys.exit("STOP: news_tone.py is not the expected version - nothing changed")
    news = news.replace(old1, new1).replace(old2, new2, 1)

b1 = ENGINE + ".bak_news_" + STAMP
b2 = NEWS + ".bak_news_" + STAMP
shutil.copy2(ENGINE, b1)
shutil.copy2(NEWS, b2)
print("backups:", b1, b2)

open(ENGINE, "w").write(src.replace(anchor, block + anchor))
open(NEWS, "w").write(news)
try:
    py_compile.compile(ENGINE, doraise=True)
    py_compile.compile(NEWS, doraise=True)
except Exception as e:
    shutil.copy2(b1, ENGINE)
    shutil.copy2(b2, NEWS)
    sys.exit("FAILED check, originals restored: %s" % e)
print("OK - news log-only patch applied, syntax checked")
print("FILES CHANGED: engine_lite.py, news_tone.py")
