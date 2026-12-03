"""Meaningful non-destructive failure-path checks for manifest/pointer/migration gates."""
import json,subprocess,sys,tempfile,shutil
from pathlib import Path
sys.dont_write_bytecode=True
from reconcile import manifest,verify_tree,gate
ROOT=Path(__file__).resolve().parents[1]
dest=Path(tempfile.mkdtemp(prefix='sml-r01-gates-',dir='/private/tmp'));sample=dest/'sample';sample.mkdir()
(sample/'file.txt').write_text('accepted bytes\n');nested=sample/'nested';nested.mkdir();(nested/'MANIFEST.json').write_text('historical manifest\n')
records=manifest(sample);assert 'nested/MANIFEST.json' in records
(sample/'MANIFEST.json').write_text(json.dumps(dict(files=records)))
assert verify_tree(sample)==2
def rejects(fn):
 try:fn()
 except (AssertionError,FileNotFoundError):return
 raise AssertionError('Unsafe state accepted')
(sample/'extra.txt').write_text('unexpected');rejects(lambda:verify_tree(sample));(sample/'extra.txt').unlink()
(sample/'file.txt').write_text('tampered');rejects(lambda:verify_tree(sample));(sample/'file.txt').write_text('accepted bytes\n')
(sample/'file.txt').chmod(0o700);rejects(lambda:verify_tree(sample))
rejects(lambda:gate(None))
fixture=dest/'source';subprocess.run(['git','clone','--no-hardlinks',str(ROOT),str(fixture)],check=True,capture_output=True)
(fixture/'release-control').mkdir(exist_ok=True)
for name in ['migrate.py','protect.py']:shutil.copy2(ROOT/'release-control'/name,fixture/'release-control'/name)
(fixture/'UNCOMMITTED_TEST_SENTINEL').write_text('Deliberate untracked change in disposable clone\n')
target=dest/'maintained';canonical=dest/'canonical'
res=subprocess.run([sys.executable,str(fixture/'release-control/migrate.py'),'apply','--target',str(target),'--canonical',str(canonical)],capture_output=True,text=True)
assert res.returncode!=0 and 'dirty source' in res.stderr and not target.exists(),res.stderr
res=subprocess.run([sys.executable,str(ROOT/'release-control/reconcile.py'),'finalize','--output',str(dest/'releases'),'--canonical',str(canonical)],capture_output=True,text=True)
assert res.returncode!=0 and not (canonical/'Release_Control/CURRENT_RELEASE').exists() and not (dest/'releases').exists()
result=dict(status='PASS',extraFileRejected=True,changedBytesRejected=True,changedModeRejected=True,nestedOriginalManifestIncluded=True,missingAcceptanceRejected=True,dirtyMigrationRejectedBeforeCopy=True,noReleasePointerPublished=True)
(ROOT/'release-control/gate-tests.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
