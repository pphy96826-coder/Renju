"""Apply verified E11 progress without changing v75 or counting inactive branches twice."""
import hashlib,csv,gzip,json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
out=HERE.parents[1]/'outputs';folder=HERE/'results'
def update():
    checked=json.loads((folder/'verified.json').read_bytes())
    other=json.loads((folder/'cross.json').read_bytes())
    digest=hashlib.sha256((folder/'proof76.json.gz').read_bytes()).hexdigest()
    if checked['sha256']!=digest or other['sha256']!=digest or other['verified']!=checked['leaves']:raise ValueError('proof changed')
    with (out/'Remaining-v75.csv').open(encoding='utf-8-sig') as f:
        title,*rows=csv.reader(f)
    old=[r for r in rows if r[1]=='E11'];new=[r for r in rows if r[1]!='E11']
    reference={j:(p,m)for j,p,m in json.loads((folder/'scope.json').read_bytes())}
    def point(v):return (15-int(v[1:]))*15+ord(v[0])-65
    for r in old:
        mask=sum(1<<point(w)for part in r[9:12]for w in part.split())
        if reference.pop(int(r[0]))!=(r[-1],format(mask,'x')) or mask.bit_count()!=int(r[4]):raise ValueError('different frontier')
    if reference or len(old)!=54 or sum(int(r[4])for r in old)!=3103:raise ValueError('missed rows')
    for name,items in [('Remaining-v76',new),('E11-v75',old)]:
        with (out/(name+'.csv')).open('w',newline='',encoding='utf-8-sig')as f:
            writer=csv.writer(f);writer.writerow(title);writer.writerows(items)
    total=dict(original=39506,closed=39506-len(new),open=len(new),remaining=sum(int(x[4])for x in new),
          by_root=dict(Counter(x[1]for x in new)),single=sum(x[4]=='1'for x in new),E11=0)
    print(total)
    (folder/'progress.json').write_text(json.dumps(total,indent=2)+'\n')
if __name__=='__main__':update()
