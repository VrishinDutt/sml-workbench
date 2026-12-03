"""Build companion independently from only its own files, using locked dependencies."""
import hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];src=ROOT/'public-companion'
dest=Path(tempfile.mkdtemp(prefix='sml-h01-clean-',dir='/private/tmp'))/'public-companion'
dest.mkdir()
# Mirror the explicit .vercelignore upload allowlist, excluding even the optional
# Python preparation tool. The production build must need only these files.
for name in ['index.html','package.json','package-lock.json','tsconfig.json','vercel.json']:shutil.copy2(src/name,dest/name)
for name in ['src','public']:shutil.copytree(src/name,dest/name)
(dest/'scripts').mkdir();shutil.copy2(src/'scripts/check-data.mjs',dest/'scripts/check-data.mjs')
subprocess.run(['npm','ci','--offline','--no-audit','--no-fund','--cache','/private/tmp/sml-h01-npm-cache'],cwd=dest,check=True)
subprocess.run(['npm','run','build'],cwd=dest,check=True)
def hashes(folder):return {p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob('*')) if p.is_file()}
assert hashes(src/'dist')==hashes(dest/'dist')
result=dict(status='PASS',cleanRoot=str(dest),acceptedEvidenceDirectoryAbsent=not (dest.parent/'evidence').exists(),pythonPreparationToolAbsent=not (dest/'scripts/prepare.py').exists(),vercelUploadAllowlistOnly=True,identicalProductionBytes=True,offlineLockfileInstall=True)
(ROOT/'release-control/clean-build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
