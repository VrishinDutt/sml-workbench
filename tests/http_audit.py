"""Live local API + real Chromium acceptance audit. Run against a running workbench."""
import json, os, uuid, urllib.request, urllib.error
from playwright.sync_api import expect, sync_playwright

base=os.environ.get('AAT_URL','http://127.0.0.1:8080')
client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(path,payload=None):
    req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),
                               headers={'Content-Type':'application/json'})
    try:
        with client.open(req,timeout=150) as r: return r.status,json.load(r)
    except urllib.error.HTTPError as e: return e.code,e.read()
ident=str(uuid.uuid4())
body=dict(id=ident,mode='history',start='2024-01-01',endExclusive='2024-04-01')
assert request('/api/runs',dict(body,endExclusive='2024-06-01'))[0]==400
assert request('/api/runs',dict(body,mode='unknown'))[0]==400
assert request('/api/runs/'+ident)[0]==404
status,row=request('/api/runs',body)
assert status==201 and row['state']=='COMPLETED' and len(row['result']['march'])==5,(status,row)
assert request('/api/runs',body)[0]==200
assert request('/api/runs',dict(body,mode='compare'))[0]==409
assert sum(str(v['id'])==ident for v in request('/api/runs')[1])==1
print('PASS valid execution / excluded dates / mode / missing ID / retry / conflicting ID',flush=True)
with sync_playwright() as p:
    opts={'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}
    browser=p.chromium.launch(**opts,args=['--js-flags=--jitless','--no-sandbox','--no-zygote','--in-process-gpu','--use-gl=angle','--use-angle=swiftshader','--single-process','--enable-features=NetworkServiceInProcess2','--disable-features=AudioServiceOutOfProcess'] if os.environ.get('CHROME_SERVERLESS') else []); page=browser.new_page(viewport={'width':1040,'height':850})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(base)
    expect(page.get_by_text("Submission reference", exact=True)).to_be_visible()
    expect(page.locator(".card strong").nth(0)).to_have_text("Tree / calendar")
    expect(page.locator(".card strong").nth(1)).to_have_text("Tree / history")
    expect(page.locator("tbody tr").first).to_contain_text("35.77")
    page.get_by_label("Period").select_option("february")
    expect(page.locator("tbody tr").first).to_contain_text("33.22")
    page.get_by_label("Metric").select_option("r2")
    expect(page.get_by_role("columnheader", name="R²", exact=True)).to_be_visible()
    slider = page.get_by_role("slider")
    initial = page.locator(".point").inner_text()
    slider.press("ArrowRight")
    expect(page.locator(".point")).not_to_have_text(initial)
    page.get_by_label("Period").select_option("march")
    page.get_by_label("Metric").select_option("mae")
    page.get_by_role("button", name="Run comparison").click()
    expect(page.get_by_text("Saved run", exact=False)).to_be_visible(timeout=150000)
    expect(page.locator("table").first.locator("tbody tr")).to_have_count(8)
    expect(page.locator("tbody").first).to_contain_text("36.15")
    page.get_by_text("History OLS diagnostics").click()
    expect(page.locator("details tbody tr")).to_have_count(8)
    run_label = page.locator(".source").inner_text()
    page.reload()
    expect(page.get_by_text("Submission reference", exact=True)).to_be_visible()
    page.get_by_role("button", name="Open run " + run_label.split()[-1]).click()
    expect(page.get_by_text(run_label, exact=True)).to_be_visible()
    page.set_viewport_size({"width":390, "height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    browser.close()
print("PASS real browser reference, metric controls, trace, compare run, diagnostics, history and mobile layout")
