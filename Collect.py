import csv,json,os,time,datetime,urllib.parse,urllib.request
T={"gold":"gold price","oil":"crude oil","natgas":"natural gas","fed":"Federal Reserve","dollar":"US dollar","euro":"euro","yen":"Japanese yen","bitcoin":"bitcoin","ethereum":"ethereum","sp500":"S&P 500","nasdaq":"Nasdaq","dax":"DAX","ftse":"FTSE 100","nikkei":"Nikkei","china":"China economy","inflation":"inflation","recession":"recession","stocks":"stock market",
"AAPL":"Apple Inc","MSFT":"Microsoft","TSLA":"Tesla","NVDA":"Nvidia","AMZN":"Amazon.com","GOOGL":"Alphabet","META":"Meta Platforms","NFLX":"Netflix","AMD":"Advanced Micro Devices","INTC":"Intel","JPM":"JPMorgan","BAC":"Bank of America","XOM":"Exxon Mobil","DIS":"Disney","BA":"Boeing","KO":"Coca-Cola","PFE":"Pfizer","WMT":"Walmart","V":"Visa"}
def tone(q):
    u="https://api.gdeltproject.org/api/v2/doc/doc?query="+urllib.parse.quote(chr(34)+q+chr(34))+"&mode=TimelineTone&format=json&timespan=24h"
    x=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=40)
    d=json.loads(x.read().decode())
    return [p["value"] for s in d.get("timeline",[]) for p in s["data"]]
now=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
new=not os.path.exists("tone.csv")
f=open("tone.csv","a",newline="")
w=csv.writer(f)
if new:
    w.writerow(["utc","topic","tone_1h","tone_24h","points"])
for k,q in T.items():
    v=None
    for a in (1,2):
        try:
            v=tone(q)
            break
        except Exception as e:
            print(k,"retry",type(e).__name__)
            time.sleep(20)
    if v:
        w.writerow([now,k,round(sum(v[-4:])/len(v[-4:]),3),round(sum(v)/len(v),3),len(v)])
    else:
        w.writerow([now,k,"","",0])
    time.sleep(6)
f.close()
print("done",now)
