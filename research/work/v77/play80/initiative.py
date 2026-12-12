"""Replay the released Black 7 against every White 6 of the 224 repaired claims."""
import csv,zipfile,sys,json,tempfile,subprocess,io
from pathlib import Path
from build import prepare,point,HERE
from collections import Counter
def run(archive,out):
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory(dir=HERE)as d:
        data=prepare(z.read,set(z.namelist()));p=Path(d)
        (p/'meta.json').write_text(json.dumps(data))
        roots=[]
        for w,x,_,b,*_ in list(csv.reader(io.StringIO(z.read('Repairs-v80.csv').decode('utf-8-sig'))))[1:]:
            roots.append([point(w),point(x),point(b)])
        assert len(set(tuple(r[:2])for r in roots))==len(roots)==224
        (p/'roots.json').write_text(json.dumps(roots))
        for j,v in enumerate(data['volumes']):(p/(str(j)+'.gz')).write_bytes(z.read(v['path']))
        (p/'core.js').write_text('global.self=global;\n'+(HERE/'engine.js').read_text()+'\n'+(HERE/'initiative.js').read_text())
        subprocess.run(['node','core.js'],cwd=p,check=True)
        rows=json.loads((p/'out.json').read_text())
    assert len(rows)==224*220
    print(Counter((r[7],r[8])for r in rows))
    with Path(out).open('w',encoding='utf-8-sig',newline='')as f:
        c=csv.writer(f)
        c.writerow(['黑一','白二','黑三','白四','黑五','白六','黑七','白六棋形','黑七成五点数','黑七后成五点','实战页输入白着'])
        c.writerows(rows)
if __name__=='__main__':run(*sys.argv[1:])
