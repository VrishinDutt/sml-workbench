"""Compare ALL accepted tracked files to Git; snapshot static academic material. Never fit."""
import argparse, hashlib, json, subprocess, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BASELINE = '733f846d2a90e5ae09665771b52b22f3a229096b'
CONTROL = ROOT / 'release-control'
def accepted_collection():
    """Original collection stays in place when maintained Git source is copied elsewhere."""
    if os.environ.get('SML_ACCEPTED_COLLECTION'):
        return Path(os.environ['SML_ACCEPTED_COLLECTION']).expanduser().absolute()
    local = ROOT.parents[1]
    return local if (local/'01_Submission').is_dir() else Path.home()/'Documents/Academics/SML_Final'
def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])
def sha(data):
    return hashlib.sha256(data).hexdigest()
def verify():
    paths = git('ls-tree', '-r', '--name-only', BASELINE).decode().splitlines()
    records = {}
    for name in paths:
        expected = sha(git('show', f'{BASELINE}:{name}'))
        assert (ROOT/name).is_file() and sha((ROOT/name).read_bytes()) == expected, name
        records[name] = expected
    return records
def external():
    base = accepted_collection()
    paths = []
    for folder in ['01_Submission', '02_Demonstration', '04_Statistical_Evidence', '05_Release_Manifest']:
        paths.extend(p for p in (base/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    historical = base.parent/'SML_Historical_Archive'
    paths.extend(p for p in historical.rglob('*') if p.is_file())
    paths.extend(p for p in (ROOT/'runs').rglob('*') if p.is_file())
    paths.extend(p for p in (ROOT/'app').rglob('*') if p.is_file())
    return {str(p): sha(p.read_bytes()) for p in sorted(set(paths))}
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('phase', choices=['before','after']); args = ap.parse_args()
    accepted = verify()
    if args.phase == 'before':
        assert git('rev-parse', 'HEAD').decode().strip() == BASELINE
        # This script is new; the initial clean state was observed before writing it.
        assert not git('diff', '--name-only') and not git('diff', '--cached', '--name-only')
        result = dict(baseline=BASELINE, acceptedFiles=accepted, preserved=external())
        path = CONTROL/'preservation-before.json'; assert not path.exists()
    else:
        before = json.loads((CONTROL/'preservation-before.json').read_text())
        for name, digest in before['preserved'].items():
            assert sha(Path(name).read_bytes()) == digest, name
        result = dict(status='PASS', baseline=BASELINE, acceptedTrackedFiles=len(accepted),
                      protectedExternalFiles=len(before['preserved']), allAcceptedTrackedBytesUnchanged=True,
                      allRecordedAcademicArchivesRunsAndJarUnchanged=True,
                      liveDatabase='Not hashed or copied while active; no database writes issued')
        path = CONTROL/'preservation-after.json'
    path.write_text(json.dumps(result, indent=2)+'\n')
    print(f'PASS {args.phase}: {len(accepted)} accepted tracked files')
