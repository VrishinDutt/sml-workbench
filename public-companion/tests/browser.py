"""Single managed headless Chromium only. Never downloads or launches installed Chrome."""
import argparse, hashlib, json, sys, urllib.parse, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:4173');ap.add_argument('--out',type=Path,default=HERE/'test-results/browser.json');args=ap.parse_args()
args.out.parent.mkdir(parents=True,exist_ok=True)
def save(value): args.out.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
try:
 from playwright.sync_api import sync_playwright, expect
except ImportError:
 save(dict(status='OUTSTANDING',reason='Playwright Python module unavailable; no installation attempted'));sys.exit(2)
def select_control(page, label):
    """Locate a nested select by its direct label text."""
    control = page.locator("label").filter(
        has=page.locator("select")
    ).locator("xpath=./select")

    matches = control.evaluate_all("""
        elements => elements.map((e, i) => ({
            index: i,
            label: Array.from(e.parentElement.childNodes)
                .filter(n => n.nodeType === Node.TEXT_NODE)
                .map(n => n.textContent)
                .join('').trim()
        }))
    """)

    indices = [m["index"] for m in matches if m["label"] == label]
    assert len(indices) == 1, (
        f"Expected one select labelled {label!r}; "
        f"found {len(indices)}. Available: {matches}"
    )
    result = control.nth(indices[0])
    expect(result).to_be_visible()
    return result

with sync_playwright() as p:
 try: browser=p.chromium.launch(headless=True)
 except Exception as e:
  save(dict(status='OUTSTANDING',reason='Existing Playwright-managed Chromium unavailable; no browser download or installed Chrome attempted',detail=str(e)));sys.exit(2)
 page=browser.new_page(viewport={'width':1280,'height':960});errors=[];failed=[];requests=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('requestfailed',lambda r:failed.append(r.url))
 page.on('response',lambda r:failed.append(f'{r.status} {r.url}') if r.status>=400 else None)
 page.on('request',lambda r:requests.append(r.url))
 d=json.loads((HERE/'public/evidence.json').read_text()); models=list(d['summary']['selection'])
 for suffix in ['', '?utm_source=chatgpt.com']:
  page.goto(args.url.rstrip('/')+'/'+suffix,wait_until='networkidle')
  expect(page.get_by_role('heading',name='Prediction under scrutiny.')).to_be_visible()
  expect(page.get_by_text('Read-only analytical interface',exact=True)).to_be_visible()
  for anchor in ['Model comparison','Forecasts','Residuals','Features','Methodology']:
   page.get_by_role('navigation').get_by_role('link',name=anchor,exact=True).click()
  for partition in ['february','march']:
   select_control(page, 'Evaluation partition').select_option(partition)
   for metric in ['mae','rmse','r2']:
    select_control(page, 'Metric').select_option(metric)
    scores=d['summary']['selection'] if partition=='february' else {s['model']:s for s in d['summary']['march']}
    for m in models:
     row=page.locator('#comparison table').first.locator('tbody tr').filter(has=page.get_by_role('rowheader',name=m,exact=False))
     expect(row.locator('td').first).to_have_text(f'{scores[m][metric]:,.6f}')
  for m in models:
   select_control(page, 'Forecast model').select_option(m)
   for w in range(5):
    select_control(page, 'March week').select_option(str(w))
    expect(page.locator('.coverage')).to_contain_text('hours in this slice')
    slider=page.get_by_label('Inspect an hour',exact=True)
    slider.focus();slider.press('End');expect(page.locator('output.point')).to_contain_text('kW')
    slider.press('Home');slider.press('ArrowRight')
  select_control(page, 'Residual population').select_option('march')
  expect(page.locator('#residuals svg')).to_be_visible()
  select_control(page, 'Residual population').select_option('training')
  select_control(page, 'Coefficient model').select_option('Tree / history')
  expect(page.locator('#features .empty')).to_contain_text('No saved coefficients')
  select_control(page, 'Coefficient model').select_option('OLS / history')
  for f in ['Feb 1–7','Feb 8–14','Feb 15–21','Feb 22–29','March']:
   select_control(page, 'Coefficient fold').select_option(f)
   expect(page.locator('#features table').first).to_contain_text('lag1')
  for ref in ['actual','lag1','weekend']:select_control(page, 'Correlation reference').select_option(ref)
  # Native selects reject unknown options; injecting an empty value exercises the guarded empty state.
  select_control(page, 'Forecast model').evaluate("e => {e.value='';e.dispatchEvent(new Event('change',{bubbles:true}));}")
  expect(page.locator('#forecast .empty')).to_contain_text('No saved trace')
  select_control(page, 'Forecast model').select_option('Tree / calendar')
  for size,name in [({'width':1280,'height':960},'desktop'),({'width':390,'height':844},'mobile')]:
   page.set_viewport_size(size)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),name
   page.screenshot(path=str(args.out.parent/f'{name}.png'),full_page=True)
 assert not errors and not failed,(errors,failed)
 assert not any('/api/' in r for r in requests),requests
 assert all(urllib.parse.urlparse(r).netloc==urllib.parse.urlparse(args.url).netloc for r in requests)
 # Production receipt binds the tested URL to every local production asset hash.
 payload={}
 for f in sorted((HERE/'dist').rglob('*')):
  if f.is_file():
   rel=f.relative_to(HERE/'dist').as_posix();expected=hashlib.sha256(f.read_bytes()).hexdigest()
   remote=urllib.request.urlopen(args.url.rstrip('/')+'/'+rel,timeout=30).read()
   assert hashlib.sha256(remote).hexdigest()==expected,rel
   payload[rel]=expected
 save(dict(status='PASS',url=args.url,browser=browser.version,managedChromium=True,workers=1,
           viewports=[[1280,960],[390,844]],cleanAndReferralURLs=True,controls=True,emptyAndInvalidSelections=True,
           noBackendRequests=True,pageErrors=errors,failedRequests=failed,payload=payload,
           visualInspection='Screenshots generated; human visual acceptance required'))
 browser.close()
