"""Serve production bytes only and test clean/referral URLs without a local backend."""
import functools,http.server,json,threading,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];dist=ROOT/'public-companion/dist'
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(dist)))
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
try:
 for suffix in ['/','/?utm_source=chatgpt.com']:
  with urllib.request.urlopen(base+suffix,timeout=5) as r:assert r.status==200 and r.read()==(dist/'index.html').read_bytes()
 for f in dist.rglob('*'):
  if f.is_file():
   with urllib.request.urlopen(base+'/'+f.relative_to(dist).as_posix(),timeout=5) as r:assert r.status==200 and r.read()==f.read_bytes()
 for path in ['/api/runs','/api/experiments','/unlisted-private-file']:
  try:urllib.request.urlopen(base+path,timeout=5);raise AssertionError('Unexpected endpoint')
  except urllib.error.HTTPError as e:assert e.code==404
 try:urllib.request.urlopen(urllib.request.Request(base+'/api/runs',data=b'{}'),timeout=5);raise AssertionError('Unexpected write endpoint')
 except urllib.error.HTTPError as e:assert e.code==501
 result=dict(status='PASS',productionBytesOnly=True,cleanAndReferralURLs=True,allAssetsByteEquivalent=True,noBackendStarted=True,apiPathsReturn404=True,postUnsupported=True,browserAcceptance='OUTSTANDING; HTTP checks do not execute JavaScript')
 (ROOT/'release-control/http-acceptance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
finally:server.shutdown();server.server_close()
