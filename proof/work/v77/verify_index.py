"""Aggregate the disjoint per-route replay reports and check the complete index."""
import json,csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
def report(directory):
    paths=sorted(directory.glob('*.repeat.json'))
    if not paths:raise ValueError('no replay reports')
    claims={};roots={}
    for path in paths:
        d=json.loads(path.read_bytes())
        expected=json.loads(path.with_name(path.name.replace('.repeat.json','.json')).read_bytes())
        if d['sha256']!=expected['sha256'] or d['depths']!=expected['depths'] or d['unused']:raise ValueError('invalid replay '+str(path))
        if claims.keys() & d['depths'].keys():raise ValueError('claim repeated')
        claims.update(d['depths']);roots.update({name:bytes.fromhex(data['prefix'])for name,data in d['roots'].items()})
    if len(roots)!=7:raise ValueError('wrong opening list')
    all4={p+bytes([w]) for p in roots.values()for w in range(225)if w not in p}
    if len(all4)!=1554 or any(bytes.fromhex(h) not in all4 for h in claims):raise ValueError('scope')
    def idx(c):return ord(c[0])-65+15*(15-int(c[1:]))
    with (directory.parents[2]/'Lines-v78.csv').open(encoding='utf-8-sig')as file:
        for row in list(csv.reader(file))[1:]:
            q=bytes(map(idx,row[:4]));all4.remove(q)
            if (claims.get(q.hex()),q.hex() in claims)!=(int(row[5])if row[5]else None,row[4]=='已复验'):raise ValueError('coverage mismatch')
    if all4:raise ValueError('incomplete index')
    print('Verified',len(claims),'of 1554 White 4 routes.')
if __name__=='__main__':report(HERE/'results')
