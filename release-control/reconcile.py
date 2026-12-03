#!/usr/bin/env python3
"""Private release reconciliation. Prepare never writes CURRENT_RELEASE. No fitting."""
import argparse,hashlib,io,json,os,shutil,subprocess,tarfile,tempfile,time,urllib.parse,sys
sys.dont_write_bytecode=True
from pathlib import Path
from protect import ROOT,BASELINE,verify,sha,accepted_collection
CONTROL=ROOT/'release-control';BASE=accepted_collection()
EXCLUDED={'.git','node_modules','.venv','__pycache__','.DS_Store'}
def copy_tree(src,dst):
 assert src.exists(),src
 for folder,dirs,names in os.walk(src,followlinks=False):
  dirs[:]=[d for d in dirs if d not in EXCLUDED]
  for name in dirs:
   assert not (Path(folder)/name).is_symlink(),f'Unclassified directory symlink: {Path(folder)/name}'
  for name in names:
   p=Path(folder)/name
   if name in EXCLUDED:continue
   assert not p.is_symlink(),f'Unclassified file symlink: {p}'
   out=dst/p.relative_to(src);out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out)
def git_source(commit,dst):
 b=subprocess.check_output(['git','-C',str(ROOT),'archive',commit])
 with tarfile.open(fileobj=io.BytesIO(b)) as tar:
  assert all(m.isfile() or m.isdir() for m in tar.getmembers()),'Repository symlink/submodule requires explicit materialization policy'
  tar.extractall(dst,filter='data')
def manifest(folder):
 return {p.relative_to(folder).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()),mode=oct(p.stat().st_mode&0o777)) for p in sorted(folder.rglob('*')) if p.is_file() and p!=folder/'MANIFEST.json'}
def verify_tree(folder):
 expected=json.loads((folder/'MANIFEST.json').read_text())['files'];actual=manifest(folder)
 assert actual==expected,dict(missing=sorted(expected.keys()-actual.keys()),extra=sorted(actual.keys()-expected.keys()),changed=[k for k in actual.keys()&expected.keys() if actual[k]!=expected[k]])
 assert not any(p.is_symlink() for p in folder.rglob('*'))
 return len(actual)
def gate(receipt):
 assert receipt and receipt.is_file(),'An explicit production acceptance receipt is required'
 subprocess.run(['npm','run','build'],cwd=ROOT/'public-companion',check=True)
 subprocess.run([__import__('sys').executable,str(CONTROL/'verify_companion.py')],check=True)
 acceptance=json.loads(receipt.read_text())
 commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
 assert commit!=BASELINE and acceptance['commit']==commit
 assert not subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'],text=True).strip(),'Dirty repository'
 subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',BASELINE,commit],check=True)
 for name in ['humanCompanionAcceptance','humanVisualAcceptance','productionAcceptance','academicMetadataAcknowledged','privateBackupCompletenessAccepted']:
  assert acceptance[name] is True,f'Acceptance gate missing: {name}'
 browser=json.loads(Path(acceptance['browserReceipt']).read_text())
 url=urllib.parse.urlparse(browser['url']);assert url.scheme=='https' and url.hostname not in {'localhost','127.0.0.1'}
 assert browser['status']=='PASS' and browser['managedChromium'] and browser['noBackendRequests']
 local={p.relative_to(ROOT/'public-companion/dist').as_posix():sha(p.read_bytes()) for p in (ROOT/'public-companion/dist').rglob('*') if p.is_file()}
 assert local==browser['payload'],'Production browser receipt does not match current build'
 assert acceptance['deploymentURL'].rstrip('/')==browser['url'].rstrip('/')
 assert acceptance['deploymentCommit']==commit,'Production deployment commit must match release'
 # Mandatory logical dumps and paired export archives must be supplied, not live pgdata.
 backups=acceptance['privateBackups'];assert backups
 labels={b['coverage'] for b in backups}
 assert {'candidate-database','candidate-exports','historical-database','historical-exports','docker-history'}<=labels
 for b in backups:
  f=Path(b['path']);assert f.is_file() and sha(f.read_bytes())==b['sha256']
  assert b['restorationVerified'] is True,'Independent database/export restoration must be accepted'
 return commit,acceptance
def build(args):
 verify();acceptance=None
 commit=BASELINE
 if args.action=='finalize':commit,acceptance=gate(args.acceptance)
 else:assert args.action=='prepare'
 work=args.output.expanduser().absolute();work.mkdir(parents=True,exist_ok=True)
 release=work/('SML-R01-'+str(time.time_ns()));release.mkdir()
 repository=release/'Repository/sml-workbench';repository.mkdir(parents=True)
 git_source(commit,repository)
 if args.action=='prepare':
  # Explicit uncommitted overlay; baseline Git source remains separately identified.
  copy_tree(ROOT/'public-companion',repository/'public-companion')
  dst=repository/'release-control';dst.mkdir(exist_ok=True)
  for p in CONTROL.iterdir():
   if p.is_file():shutil.copy2(p,dst/p.name)
 shutil.copytree(ROOT/'app',repository/'app')
 copy_tree(ROOT/'runs',repository/'runs')
 copy_tree(BASE/'01_Submission',release/'Deliverables/01_Submission')
 copy_tree(BASE/'02_Demonstration',release/'Deliverables/02_Demonstration')
 copy_tree(BASE/'04_Statistical_Evidence',release/'Release_Control/Original/04_Statistical_Evidence')
 copy_tree(BASE/'05_Release_Manifest',release/'Release_Control/Original/05_Release_Manifest')
 copy_tree(BASE/'Hosting',release/'Hosting/Original')
 shutil.copy2(BASE/'START_HERE.md',release/'Release_Control/Original/START_HERE.md')
 copy_tree(BASE.parent/'SML_Historical_Archive',release/'Release_Control/Private_Backups/Historical')
 copy_tree(ROOT/'public-companion/dist',release/'Hosting/public-companion')
 # Portable demonstration wrapper preserves the accepted original under Original/.
 demo=release/'Deliverables/02_Demonstration/launch.sh';original=release/'Release_Control/Original/02_Demonstration/launch.sh'
 original.parent.mkdir(parents=True);shutil.copy2(demo,original)
 demo.write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd "$(dirname "$0")/../../Repository/sml-workbench"\nexec bash launch-candidate.sh\n');demo.chmod(0o755)
 if acceptance:
  dest=release/'Release_Control/Private_Backups/Accepted';dest.mkdir(parents=True)
  for i,b in enumerate(acceptance['privateBackups']):shutil.copy2(b['path'],dest/f'{i:02d}-{Path(b["path"]).name}')
  shutil.copy2(args.acceptance,release/'Release_Control/acceptance.json')
  shutil.copy2(acceptance['browserReceipt'],release/'Release_Control/production-browser.json')
 # Scan plaintext exact local credentials; never print the secret on failure.
 secrets=[]
 for n in ['pg-password','container.env']:
  f=ROOT/'.local'/n
  if f.exists():secrets.append(f.read_bytes().strip().split(b'=',1)[-1])
 for f in release.rglob('*'):
  if f.is_file():assert not any(s and s in f.read_bytes() for s in secrets),f'Private runtime credential found in {f.relative_to(release)}'
 record=dict(schemaVersion=1,status='DRAFT_UNCOMMITTED_NOT_PRODUCTION_ACCEPTED' if not acceptance else 'ACCEPTED',
  sourceCommit=commit,acceptedStatisticalCommit=BASELINE,uncommittedOverlay=not bool(acceptance),
  exclusions=['.git (source materialized with git archive)','node_modules / .venv / __pycache__ / .DS_Store (machine-specific caches)',
  'candidate .local: live cluster is not a consistent backup; secrets retained at source; finalization requires verified logical dump',
  'predecessor live native clusters and Docker volumes: retained at source; finalization requires accepted paired backups'],
  privateRuntimeState='Historical logical dump and paired exports included; draft candidate database/Docker backup coverage remains outstanding',
  files=manifest(release))
 (release/'MANIFEST.json').write_text(json.dumps(record,indent=2)+'\n');count=verify_tree(release)
 archive=release.with_suffix('.tar.gz')
 with tarfile.open(archive,'w:gz') as tar:tar.add(release,arcname='SML')
 extraction=Path(tempfile.mkdtemp(prefix='sml-r01-extract-',dir='/private/tmp'))
 with tarfile.open(archive) as tar:
  assert all(m.isfile() or m.isdir() for m in tar.getmembers());tar.extractall(extraction,filter='data')
 assert verify_tree(extraction/'SML')==count
 # Independent extracted verifier uses only its embedded manifest and stdlib.
 subprocess.run([__import__('sys').executable,str(extraction/'SML/Repository/sml-workbench/release-control/reconcile.py'),'verify','--directory',str(extraction/'SML')],check=True)
 receipt=dict(status='PASS',release=str(release),archive=str(archive),archiveSha256=sha(archive.read_bytes()),
  manifestSha256=sha((release/'MANIFEST.json').read_bytes()),files=count,independentExtraction=str(extraction/'SML'),
  pointerPublished=False,scope='File identity and clean extraction only; not fresh-machine app or database restoration')
 (work/'last-reconciliation.json').write_text(json.dumps(receipt,indent=2)+'\n')
 if acceptance:
  # Last operation, after all gates and extraction verification. Never used in prepare.
  pointer=args.canonical.expanduser()/'Release_Control/CURRENT_RELEASE'
  assert pointer.parent.is_dir(),'Prepare canonical structure first'
  if pointer.exists():shutil.copy2(pointer,pointer.with_name('CURRENT_RELEASE.previous-'+str(time.time_ns())))
  tmp=pointer.with_name('.CURRENT_RELEASE.pending');tmp.write_text(json.dumps({**receipt,'commit':commit,'deploymentURL':acceptance['deploymentURL'],'pointerPublished':True},indent=2)+'\n');tmp.replace(pointer)
  receipt['pointerPublished']=True
 print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','finalize','verify']);ap.add_argument('--output',type=Path,default=CONTROL/'work');ap.add_argument('--directory',type=Path);ap.add_argument('--acceptance',type=Path);ap.add_argument('--canonical',type=Path,default=Path.home()/'Documents/Academics/Semester_V/SML');args=ap.parse_args()
 if args.action=='verify':print(f'PASS independent manifest: {verify_tree(args.directory)} files')
 else:build(args)
