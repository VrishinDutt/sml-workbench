#!/usr/bin/env python3
"""Prepare structure or copy a committed repository. Never moves a database or source."""
import argparse,hashlib,json,os,shutil,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOME_BASE=Path.home()/'Documents/Academics'
BASELINE='733f846d2a90e5ae09665771b52b22f3a229096b'
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args],text=True).strip()
def run(args):
 canonical=args.canonical.expanduser().absolute();target=args.target.expanduser().absolute()
 assert not canonical.is_relative_to(ROOT) and not target.is_relative_to(ROOT)
 state=canonical/'Release_Control/migration-state.json'
 if args.action=='prepare':
  for name in ['Deliverables','Hosting','Release_Control','Repository']:
   folder=canonical/name;folder.mkdir(parents=True,exist_ok=True)
   note=folder/'PREPARED.md'
   if not note.exists():note.write_text(f'# {name}\n\nPrepared for SML-H01/R01. Original candidate remains at {ROOT}.\nNo repository or database has been moved. Run release-control/migrate.py plan before apply.\n')
  print(f'Prepared {canonical}; no migration or release pointer');return
 if args.action=='rollback':
  s=json.loads(state.read_text());assert s['source']==str(ROOT) and s['target']==str(target)
  assert target.is_dir() and not target.is_symlink()
  assert subprocess.check_output(['git','-C',str(target),'rev-parse','HEAD'],text=True).strip()==s['commit']
  assert not subprocess.check_output(['git','-C',str(target),'status','--porcelain'],text=True).strip(),'Preserve new edits manually before rollback'
  for name,value in s['links'].items():assert Path(name).is_symlink() and os.readlink(name)==value
  launcher=canonical/'Repository/launch.sh';assert hashlib.sha256(launcher.read_bytes()).hexdigest()==s['launcherSha256']
  quarantine=target.with_name(target.name+'.rollback-'+str(time.time_ns()));target.rename(quarantine)
  for name in s['links']:Path(name).unlink()
  launcher.unlink();s['rolledBackTo']=str(quarantine);state.write_text(json.dumps(s,indent=2)+'\n')
  print(f'Rolled back; copied repository retained at {quarantine}');return
 assert ROOT.is_dir() and (ROOT/'.git').is_dir(),'Run from original candidate'
 subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',BASELINE,'HEAD'],check=True)
 from protect import verify,accepted_collection
 verify()
 assert not target.exists() and not target.is_symlink(),'Target already exists; refusing merge/overwrite'
 findings=dict(source=str(ROOT),target=str(target),canonical=str(canonical),commit=git('rev-parse','HEAD'),
  originalCandidateRetained=True,databaseMigration=False,launch='Compatibility wrapper delegates to original candidate',
  composeIdentity='sml_final_candidate; named db_data/runs volumes remain unchanged',
  originalRuntime=str(ROOT/'.local'),environment='Reuses existing provisioned interpreter by symlink; no packages installed')
 if args.action=='plan':print(json.dumps(findings,indent=2));return
 assert not git('status','--porcelain'),'Commit and accept companion first; migration refuses dirty source'
 assert (ROOT/'public-companion/src/main.tsx').is_file()
 assert not state.exists(),'Existing migration receipt; inspect before applying'
 for name in ['Deliverables/accepted','Hosting/public-companion','Repository/sml-workbench','Repository/launch.sh']:
  p=canonical/name;assert not p.exists() and not p.is_symlink(),p
 # Runtime must be launched through the compatibility wrapper: direct cloned launch sees
 # a different PostgreSQL data_directory identity and correctly refuses the linked cluster.
 interpreter=ROOT/'.venv'
 if not (interpreter/'bin/python').exists():interpreter=HOME_BASE/'Semester_V/SML_Workbench_Iteration/.venv'
 assert (interpreter/'bin/python').exists(),'Provisioned interpreter missing; set up separately'
 assert (ROOT/'.local/pgdata/PG_VERSION').read_text().strip()=='16'
 estimate=sum(p.stat().st_size for base in [ROOT/'.git',ROOT/'app'] for p in base.rglob('*') if p.is_file())+sum((ROOT/n).stat().st_size for n in git('ls-files').splitlines())
 existing=target.parent
 while not existing.exists():existing=existing.parent
 assert shutil.disk_usage(existing).free>2*estimate+64*1024*1024,'Insufficient free space for independent clone and rollback margin'
 target.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(['git','clone','--no-hardlinks',str(ROOT),str(target)],check=True)
 subprocess.run(['git','-C',str(target),'remote','set-url','origin',git('remote','get-url','origin')],check=True)
 shutil.copytree(ROOT/'app',target/'app')
 for name,value in [('.local',ROOT/'.local'),('runs',ROOT/'runs'),('.venv',interpreter)]:
  (target/name).symlink_to(value,target_is_directory=True)
 links={}
 for name,value in [('Deliverables/accepted',accepted_collection()/'01_Submission'),('Hosting/public-companion',target/'public-companion'),('Repository/sml-workbench',target)]:
  p=canonical/name;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(value,target_is_directory=True);links[str(p)]=str(value)
 launcher=canonical/'Repository/launch.sh'
 launcher.write_text('#!/usr/bin/env bash\nset -euo pipefail\nexport AAT_PYTHON='+__import__('shlex').quote(str(interpreter/'bin/python'))+'\nexec bash '+__import__('shlex').quote(str(ROOT/'launch-candidate.sh'))+'\n');launcher.chmod(0o755)
 for n in git('ls-files').splitlines():
  assert (target/n).read_bytes()==(ROOT/n).read_bytes(),n
 s={**findings,'links':links,'launcherSha256':hashlib.sha256(launcher.read_bytes()).hexdigest()}
 state.parent.mkdir(parents=True,exist_ok=True);state.write_text(json.dumps(s,indent=2)+'\n')
 print('PASS copied and verified committed source; original launch/runtime retained. No database moved.')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','plan','apply','rollback']);ap.add_argument('--canonical',type=Path,default=HOME_BASE/'Semester_V/SML');ap.add_argument('--target',type=Path,default=HOME_BASE/'GitHub/sml-workbench');run(ap.parse_args())
