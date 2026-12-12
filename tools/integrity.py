"""Check the checked-in public v80 files, independently of local build output."""
import hashlib
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / 'proof'
MANIFEST = '8f734558bdb2cebc76e171ddf235af97939bad95527aa3b001a195b0719f615a'

def check(source=PROOF):
    manifest = (source / 'SHA256SUMS').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != MANIFEST:
        raise ValueError('wrong v80 manifest')
    seen = set()
    for line in manifest.decode().splitlines():
        digest, name = line.split('  ', 1)
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or name in seen:
            raise ValueError(name)
        path = source / name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'file changed: {name}')
        seen.add(name)
    if len(seen) != 198 or sum(x.endswith('.json.gz') for x in seen) != 62:
        raise ValueError('wrong release inventory')
    return seen

if __name__ == '__main__':
    print('PASS', len(check()), 'public release files including all 62 proof volumes')
