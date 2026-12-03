"""Deterministic serialization only. No imports from the statistical engine."""
import csv, hashlib, json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT/'public-companion'
BASELINE = '733f846d2a90e5ae09665771b52b22f3a229096b'
NAMES = ['summary.json','predictions.csv','training_residuals.csv','fold_scores.csv','coefficients.csv','feature_selection.csv','correlations.csv','descriptive.csv']
NUMERIC = {'actual','predicted','fitted','residual','value','n','train_n','mae','rmse','r2','alpha'}
def digest(b): return hashlib.sha256(b).hexdigest()
def rows(name):
    with (ROOT/'evidence'/name).open(newline='') as f:
        return [{k: float(v) if k in NUMERIC or name in ['correlations.csv','descriptive.csv'] and k else v for k,v in r.items()} for r in csv.DictReader(f)]
sources = {}
for name in NAMES:
    b = (ROOT/'evidence'/name).read_bytes()
    assert b == subprocess.check_output(['git','-C',str(ROOT),'show',f'{BASELINE}:evidence/{name}'])
    sources[name] = digest(b)
data = {'summary':json.loads((ROOT/'evidence/summary.json').read_text())}
for name in NAMES[1:]: data[name[:-4]] = rows(name)
payload = (json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
(HERE/'public').mkdir(exist_ok=True)
(HERE/'public/evidence.json').write_bytes(payload)
provenance = dict(schemaVersion=1, acceptedCommit=BASELINE, sources=sources, outputSha256=digest(payload),
    transform='Python stdlib csv.DictReader: numeric fields converted to IEEE-754 doubles, others strings; summary verbatim JSON values; UTF-8 compact JSON, original row order, no rounding, no fitting, no imputation. UI computes residuals, counts and histogram bins only.',
    transformSha256=digest(Path(__file__).read_bytes()),
    schemas={n:list(data[n[:-4]][0]) for n in NAMES[1:]},
    rowCounts={n:len(data[n[:-4]]) for n in NAMES[1:]},
    license='CC BY 4.0',source='https://doi.org/10.5281/zenodo.22877098',
    modifications='January–March extract, accepted modelling outputs and deterministic serialization; no endorsement implied')
(HERE/'public/provenance.json').write_text(json.dumps(provenance,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(provenance['rowCounts']))
