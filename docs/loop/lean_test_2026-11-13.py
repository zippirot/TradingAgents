import json, pathlib, glob, collections, statistics as st, sys
from decimal import Decimal as D
from tradingagents.agents.scenario_return import annual_return
home = pathlib.Path.home()/".tradingagents/loop"
def load(label):
    out = {(r["ticker"], r["date"]): r for r in json.loads((home/f"outcome-check-{label}.json").read_text())[label]["rows"]}
    seen=set(); rows=[]
    for f in sorted(glob.glob(str(home/f"logs-oc-{label}-*/*/TradingAgentsStrategy_logs/full_states_log_*.json"))):
        s=json.load(open(f)); s=next(iter(s.values())) if len(s)==1 else s
        k=(s["company_of_interest"], s["trade_date"])
        if k in seen: continue
        seen.add(k); o=out.get(k)
        if not o or not o.get("stock_view") or o["excess_63"] is None or o["return_gap_points"] is None: continue
        sd=(s.get("decision_context") or {}).get("scenario_decision") or {}
        acc=[c for c in sd.get("cases",[]) if c.get("disposition")=="accepted" and c.get("weight")]
        band=float(((sd.get("hold_band") or {}).get("points")) or 5)
        ok=all(c.get("return_parts_earnings") and c.get("annual_return") for c in acc) and acc
        new=None
        if ok:
            old=sum(float(c["weight"])*float(c["annual_return"]) for c in acc)
            res={}
            for name,share in (("held",1.0),("half",0.5)):
                tot=0
                for c in acc:
                    p=c["return_parts_earnings"]; mt=float(p["multiple_today"]); mc=float(p["multiple_case"])
                    m=mc+(mt-mc)*share
                    r=annual_return(D(str(float(p["eps_case"])*m)), D(c["quote"]["close"]), c["quote"]["session_date"], c["period_end"])
                    if r is None: tot=None; break
                    tot+=float(c["weight"])*float(r)
                res[name]=None if tot is None else o["return_gap_points"]+(tot-old)*100
            new=res
        rows.append(dict(k=k,o=o,band=band,new=new, mt=st.mean(float(c["return_parts_earnings"]["multiple_today"]) for c in acc) if ok else None))
    return rows
view=lambda g,b: "Attractive" if g>b else "Unattractive" if g<-b else "Fair"
def rank(xs,ys):
    def rk(v):
        o=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v)
        for i,j in enumerate(o): r[j]=i
        return r
    return st.correlation(rk(xs),rk(ys)) if len(xs)>2 else float("nan")
def score(rows, gapfn, title):
    v=[(view(gapfn(r),r["band"]), r["o"]["excess_63"], gapfn(r), r["k"][0]) for r in rows]
    c=collections.Counter(x[0] for x in v)
    dirn=[(a=="Attractive")==(e>0) for a,e,_,_ in v if a!="Fair"]
    by=lambda w: (lambda l: f"{st.mean(l):+5.1f} ({len(l)})" if l else "  none")([e for a,e,_,_ in v if a==w])
    print(f"  {title:28} A/F/U {c['Attractive']:2}/{c['Fair']:2}/{c['Unattractive']:2}  right {sum(dirn)} of {len(dirn)} ({100*sum(dirn)/max(1,len(dirn)):.0f}%)  Attr {by('Attractive')} Fair {by('Fair')} Unattr {by('Unattractive')}  rank {rank([x[2] for x in v],[x[1] for x in v]):+.2f}")
allr=[]
for label in ("cycle1","s2base"):
    rows=load(label); use=[r for r in rows if r["new"] and r["new"]["held"] is not None]
    print(label, "views", len(rows), "usable for the test", len(use), "companies", len({r["k"][0] for r in use}))
    score(use, lambda r:r["o"]["return_gap_points"], "as the app computed")
    score(use, lambda r:r["new"]["half"], "half the multiple change")
    score(use, lambda r:r["new"]["held"], "multiple held at today's")
    allr+=use
print("both lists", len(allr))
score(allr, lambda r:r["o"]["return_gap_points"], "as the app computed")
score(allr, lambda r:r["new"]["half"], "half the multiple change")
score(allr, lambda r:r["new"]["held"], "multiple held at today's")
# sanity: app view vs my view from saved gap
print("my reading of the saved gap matches the app's view in", sum(view(r["o"]["return_gap_points"],r["band"])==r["o"]["stock_view"] for r in allr), "of", len(allr))
# per company, mean gap held vs excess
t=collections.defaultdict(list)
for r in allr: t[r["k"][0]].append(r)
print("company: app gap -> held gap | excess63")
for k,v in sorted(t.items(), key=lambda kv: st.mean(r["o"]["excess_63"] for r in kv[1])):
    print(f"  {k:5} {st.mean(r['o']['return_gap_points'] for r in v):+6.1f} -> {st.mean(r['new']['held'] for r in v):+6.1f} | {st.mean(r['o']['excess_63'] for r in v):+6.1f}")
