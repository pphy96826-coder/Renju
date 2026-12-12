from pathlib import Path
import json, gzip, hashlib, collections
P=Path(__file__).resolve().parent
C=P/'cache'
def serialize():
    raw=(C/'policy.bin').read_bytes()
    pack=gzip.compress(raw,6,mtime=0)
    # Avoid a platform-specific OS byte in the gzip header.
    pack=pack[:9]+b'\xff'+pack[10:]
    (C/'policy.gz').write_bytes(pack)
    import re
    count=int(re.search('^ids ([0-9]+)',(C/'compile.log').read_text(),re.M)[1])
    m=json.loads((C/'manifest.json').read_text())
    doc={k:m[k]for k in ('pins','physical','sha256','names')}
    doc['count']=count
    doc['size']=len(raw)
    doc['digest']=hashlib.sha256(raw).hexdigest()
    first=collections.defaultdict(lambda:[0]*225)
    for row in (C/'roots.tsv').read_text().splitlines():
        w,b,x,i,d,v=map(int,row.split())
        assert m['physical'][str(w)][2]==b and first[w][x]==0 and m['claims'][str(w)][str(x)][0]==v
        assert i>0 and i<count
        first[w][x]=i
    assert len(first)==35 and all(row.count(0)==3 for row in first.values())
    doc['first']=first
    text=json.dumps(doc,ensure_ascii=False,separators=(',',':'))
    (C/'meta.json').write_text(text)
    return text,pack
if __name__=='__main__':serialize()
