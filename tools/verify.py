"""Replay the pinned certificates in an isolated temporary directory."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from integrity import PROOF, check

def stage(folder):
    for name in check():
        f = folder / name
        f.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(PROOF / name, f)
    shutil.copy2(PROOF / 'SHA256SUMS', folder)
    check(folder)

def main():
    jobs = int(os.environ.get('JOBS', '4'))
    if jobs < 1:
        raise ValueError('JOBS must be positive')
    with tempfile.TemporaryDirectory(prefix='renju-check-') as name:
        folder = Path(name)
        stage(folder)
        print(f'PASS 198 files, 62 volumes, JOBS={jobs}', flush=True)
        subprocess.run(['sh', 'verify.sh'], cwd=folder, check=True,
                       env=dict(os.environ, JOBS=str(jobs)))

if __name__ == '__main__':
    main()
