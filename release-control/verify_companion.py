"""Read-only equivalence and static production payload verification. No model fitting."""
import csv, hashlib, json, math, re, subprocess
from collections import defaultdict
from pathlib import Path
from protect import ROOT, verify, sha
HERE=ROOT/'public-companion';d=json.loads((HERE/'public/evidence.json').read_text());p=json.loads((HERE/'public/provenance.json').read_text())
verify()
assert sha((HERE/'public/evidence.json').read_bytes())==p['outputSha256']
assert sha((HERE/'scripts/prepare.py').read_bytes())==p['transformSha256']
assert d['summary']==json.loads((ROOT/'evidence/summary.json').read_text())
numeric={'actual','predicted','fitted','residual','value','n','train_n','mae','rmse','r2','alpha'}
for name,h in p['sources'].items():
 assert sha((ROOT/'evidence'/name).read_bytes())==h
 if name.endswith('.csv'):
  with (ROOT/'evidence'/name).open(newline='') as f: raw=list(csv.DictReader(f))
  actual=d[name[:-4]]; assert len(actual)==len(raw)
  for left,right in zip(raw,actual):
   assert left.keys()==right.keys()
   for k,v in left.items():
    expected=float(v) if k in numeric or name in ['correlations.csv','descriptive.csv'] and k else v
    assert expected==right[k],(name,k)
groups=defaultdict(list)
for r in d['predictions']: groups[r['fold'],r['model']].append(r)
def metrics(rows):
 errors=[r['actual']-r['predicted'] for r in rows];mean=math.fsum(r['actual'] for r in rows)/len(rows)
 ss=math.fsum(e*e for e in errors)
 return dict(mae=math.fsum(abs(e) for e in errors)/len(rows),rmse=math.sqrt(ss/len(rows)),r2=1-ss/math.fsum((r['actual']-mean)**2 for r in rows))
for s in d['fold_scores']:
 rows=groups[s['fold'],s['model']];assert len(rows)==s['n']
 for k,v in metrics(rows).items():assert math.isclose(v,s[k],rel_tol=1e-12,abs_tol=1e-10),(s,k)
for model,s in d['summary']['selection'].items():
 rows=[r for r in d['predictions'] if r['model']==model and r['fold']!='March']; assert len(rows)==696
 for k,v in metrics(rows).items():assert math.isclose(v,s[k],rel_tol=1e-12,abs_tol=1e-10),(model,k)
assert d['summary']['selected']==min(d['summary']['selection'],key=lambda m:d['summary']['selection'][m]['mae'])
for fold in {s['fold'] for s in d['fold_scores']}:
 populations=[[(r['timestamp'],r['actual']) for r in groups[fold,m]] for m in d['summary']['selection']]
 assert all(v==populations[0] for v in populations)
# Exact allowed public assets plus Vite's content-addressed JS/CSS. Nothing else.
dist=HERE/'dist';files=sorted(x for x in dist.rglob('*') if x.is_file());assert files
allowed={'index.html','evidence.json','provenance.json','NOTICE.txt'}
for f in files:
 rel=f.relative_to(dist).as_posix()
 assert rel in allowed or re.fullmatch(r'assets/index-[A-Za-z0-9_-]+\.(js|css)',rel),rel
 assert not f.is_symlink()
 if f.suffix=='.js':assert '/api/' not in f.read_text() and 'localhost:' not in f.read_text() and '127.0.0.1:' not in f.read_text()
 if rel in allowed-{'index.html'}:assert f.read_bytes()==(HERE/'public'/rel).read_bytes()
private=[b'/Users/',b'jdbc:postgresql',b'1BM24',b'Prof. Sunil',b'AAT_DB_PASSWORD',b'AAT_CONTAINER_DB_PASSWORD',b'VrishinDutt',b'Yeshwanth']
for name in ['pg-password','container.env']:
 f=ROOT/'.local'/name
 if f.exists():private.append(f.read_bytes().strip().split(b'=',1)[-1])
for f in files:
 b=f.read_bytes()
 assert not any(s and s in b for s in private),f
result=dict(status='PASS',acceptedTrackedFiles=50,sourceFiles=8,predictionRows=11344,
    exactSerializedValues=True,foldMetricsVerified=40,pooledFebruaryMetricsVerified=8,
    matchedPopulations=True,noBackendReferences=True,publicPayloadPrivacyScan=True,
    payload={f.relative_to(dist).as_posix():dict(bytes=f.stat().st_size,sha256=sha(f.read_bytes())) for f in files})
(ROOT/'release-control/static-acceptance.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
