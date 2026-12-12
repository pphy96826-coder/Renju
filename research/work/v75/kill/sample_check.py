"""Recheck the pilot results on the same 50 sampled prefixes without a solver or C code."""
from pathlib import Path
from hashlib import sha256
import json, gzip
if __package__:
    from .setcheck import check
else:
    from setcheck import check

ROOT=Path(__file__).resolve().parent
def run():
    sample=json.loads((ROOT/'sample.json').read_bytes())
    src=(ROOT.parent/'results/pilot.json.gz').read_bytes()
    result=json.loads(gzip.decompress(src))
    cases=set(sample['cases'])
    matches={}
    for j,w,t,*_ in result['results']:
        if not t or t['p'] not in cases:continue
        h=t['p']
        assert h not in matches and int(h[-2:],16)==w
        matches[h]=check(bytes.fromhex(h), t)
    expected=set(h for r in sample['runs'] for h,*_ in r['wins'])
    assert expected<=set(matches)
    print('set judge',len(matches),'nodes',sum(r['nodes'] for r in matches.values()),'white',sum(r['white'] for r in matches.values()))
    (ROOT/'sample_check.json').write_text(json.dumps(dict(sha256=sha256(src).hexdigest(),verified=matches),indent=2)+'\n')
if __name__=='__main__':run()
