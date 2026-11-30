"""Independent row-level audit. Run from any directory with Python 3."""
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

root=Path(__file__).resolve().parents[1]
evidence=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'evidence'
def rows(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))
def check(condition,msg):
    if not condition: raise AssertionError(msg)
def close(a,b): return math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-9)

raw=root/'data/jan_mar.csv'
s=json.loads((evidence/'summary.json').read_text())
check(hashlib.sha256(raw.read_bytes()).hexdigest()==s['datasetSha256']=='800eb39ee080dcb43d30f33eabc517fa1962334bb1564a5c9d3f68f18bad4cde','input identity')
y={datetime.fromisoformat(row['timestamp']):float(row['El. Boiler consumption [kW]']) for row in rows(raw)}
step=timedelta(hours=1)
eligible={t for t in y if all(t-h*step in y for h in range(25))}
check(len(y)==2183 and len(eligible)==2138 and max(y)<datetime(2024,4,1),'development window')
dates=[('Feb 1–7',1,8),('Feb 8–14',8,15),('Feb 15–21',15,22),('Feb 22–29',22,30)]
expected={f:{t for t in eligible if t.month==2 and a<=t.day<b} for f,a,b in dates}
expected['March']={t for t in eligible if t.month==3}
scores=rows(evidence/'fold_scores.csv')
pred=defaultdict(dict)
for r in rows(evidence/'predictions.csv'):
    t=datetime.fromisoformat(r['timestamp']); key=(r['fold'],r['model'])
    check(t not in pred[key] and t in expected[key[0]],'duplicate or unexpected label')
    check(close(r['actual'],y[t]),'target mismatch')
    p=float(r['predicted'])
    if key[1]=='Persistence': check(close(p,y[t-step]),'clock lag')
    pred[key][t]=p
models=set(s['selection'])
check(len(models)==(8 if s['mode']=='compare' else 5),'number of models')
check(len(scores)==len(models)*5==len(pred),'fold coverage')
feb_abs=defaultdict(list)
for score in scores:
    f,name=score['fold'],score['model']; series=pred[f,name]
    check(set(series)==expected[f] and len(series)==int(score['n']),'unequal sample')
    err=[y[t]-p for t,p in series.items()]; mean=statistics.mean(y[t] for t in series)
    ss=sum(e*e for e in err); total=sum((y[t]-mean)**2 for t in series)
    vals=[statistics.mean(abs(e) for e in err), math.sqrt(ss/len(err)),1-ss/total]
    check(all(close(score[k],v) for k,v in zip(['mae','rmse','r2'],vals)),'metric mismatch')
    if f!='March': feb_abs[name].extend(abs(e) for e in err)
    else:
        m=next(m for m in s['march'] if m['model']==name)
        check(all(close(m[k],score[k]) for k in ['mae','rmse','r2','n']),'display mismatch')
for m,e in feb_abs.items(): check(close(statistics.mean(e),s['selection'][m]['mae']),'selection metric')
check(min(feb_abs,key=lambda m:statistics.mean(feb_abs[m]))==s['selected'],'selection used wrong period')
print(f"PASS | {len(y)} input rows | {len(eligible)} eligible | {len(scores)} model-fold scores | {len(expected['March'])} common March targets | selected {s['selected']}")
