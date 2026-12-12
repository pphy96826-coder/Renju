"""Build deterministic all-empty-point continuation certificates from the sealed graph."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent.parent
for lib in [root.parent/'graph-v43'/'src',root/'base'/'graph-v43'/'src']:
    if (lib/'closure43.py').is_file():
        sys.path.insert(0,str(lib))
        break
import closure43
closure43.D=root/'sealed-6'
if __name__=='__main__':
    if not (closure43.D/'seal.json').is_file():raise RuntimeError('not sealed')
    closure43.main()
