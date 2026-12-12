from snapshot78 import *
from publish27 import PUB,sheet
from sym.symmetry import name,pt,REPS,images
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
from collections import Counter
import csv,shutil
D=DATA/'attack80'
def ready():
    tag,ps,left=snapshot();require(not left,'original')
    counts=sum(readfile(DATA/(b+'.json'))['decisions']for a,b in ps)+34867
    s=readfile(D/'summary.json')
    require(s['complete']and s['verified']==5994 and s['closed_roots']==27,'target')
    counts+=sum(r['decisions']for r in s['roots'].values())
    depths={}
    for a,b in ps:depths.update(readfile(DATA/(b+'.json'))['depths'])
    black=readfile(DATA/'b5index.json')
    require(black.keys()==depths.keys(),'Black 5')
    group={}
    def put(q,b,d):
        require(len(set(q))==len(q)==4 and b not in q and 5<=d<=35 and d%2,'line')
        rec=group.setdefault(q[1],dict(w=q[1],b=q[2],orbit=sorted(set(images(q[1]))),moves={}))
        require(q[2]==rec['b'] and q[3]not in rec['moves'],'ambiguous')
        rec['moves'][q[3]]=[b,d,0]
    for h,d in depths.items():put(bytes.fromhex(h),black[h],d)
    with (PUB/'Lines-v76.csv').open(encoding='utf-8-sig')as f:
        for a,b,d,_,line in list(csv.reader(f))[1:]:
            q=bytes(map(pt,['H8','E11','I7',a]))
            require(line.startswith('H8 E11 I7 '+a+' '+b+' '),'E11')
            put(q,pt(b),int(d))
    targets=[];changes=[];summary=[]
    for w in REPS:
        if w in group:continue
        stem='H8-'+name(w)+'-I7'
        routes=readfile(D/(stem+'.routes.json'))['routes']
        old=readfile(DATA/'checked79'/(stem+'.routes.json'))['routes']
        checked=readfile(D/(stem+'.verified.json'))
        require(hashlib.sha256((D/(stem+'.proof.json.gz')).read_bytes()).hexdigest()==checked['sha256'] and checked['claims']==222 and not checked['unused'],'target')
        for a,r in routes.items():
            q=bytes.fromhex(r['q']);d=checked['depths'][q.hex()]
            require(q==bytes([112,w,128,pt(a)])and r['absolute_bound']==d,'target')
            put(q,pt(r['black5']),d)
            targets.append([name(w),'I7',a,r['black5'],'已复验',d,0])
            if not old[a]['absolute_bound']:
                changes.append([name(w),a,old[a]['black5'],r['black5'],d,'是'if r['black5']!=old[a]['black5']else '否'])
    ordered=[group[w]for w in REPS]
    require(len(group)==35 and len(changes)==224 and all(len(r['moves'])==222 for r in ordered),'complete')
    rows=[]
    for r in ordered:
        for x,(b,d,_)in sorted(r['moves'].items()):
            rows.append(['H8',name(r['w']),name(r['b']),name(x),name(b),d,'已复验'])
        summary.append([name(r['w']),name(r['b']),len(r['orbit']),222,max(t[1]for t in r['moves'].values()),' '.join(map(name,r['orbit']))])
    sheet('All-v80.csv',['黑一','白二','黑三','白四','黑五','最晚黑胜手数','进度'],rows)
    sheet('Targets-v80.csv',['白二','黑三','白四','黑五','状态','最晚获胜手数','缺口数'],targets)
    sheet('Openings-v80.csv',['白二代表','黑三','对应位置数','已证白四','最晚黑胜手数','覆盖的白二'],summary)
    sheet('Repairs-v80.csv',['白二','白四','先前候选黑五','最终黑五','最晚黑胜手数','黑五已换'],changes)
    shutil.copyfile(DATA/'attack80.csv',PUB/'Physical-v80.csv')
    html=(HERE/'atlas78.html').read_text().replace('PAYLOAD',json.dumps(ordered,separators=(',',':'))).replace('v78','v80').replace('白二代表与白四证明进度','白二代表与白四证明').replace('待补表示当前策略仍有缺口，胜负未定。','所有代表均已复验。任意走白棋，请打开配套的实战棋盘。')
    (PUB/'All-v80.html').write_text(html)
    print('changes',Counter(r[-1]for r in changes),'decisions',counts,'depths',Counter(x[4]for x in summary),flush=True)
    return counts,summary,changes
def package():
    counts,summary,changes=ready()
    text=(HERE/'release80.md').read_text().replace('@@COUNT@@',f'{counts:,}').replace('@@CHANGE@@',str(sum(row[-1]=='是'for row in changes)))
    (PUB/'Summary-v80.md').write_text(text)
    out=PUB/'Renju-v80.zip'
    with ZipFile(out.with_suffix('.part'),'w',ZIP_DEFLATED,compresslevel=3)as z:
        done={}
        def put(path,data):
            require(path not in done,'duplicate path '+path)
            done[path]=hashlib.sha256(data).hexdigest()
            z.writestr(path,data,compress_type=ZIP_STORED if path.endswith('.gz') else ZIP_DEFLATED)
        with ZipFile(PUB/'Renju-v78.zip')as prev:
            for n in prev.namelist():
                if n.startswith('work/') or n=='Lines-v78.csv':put(n,prev.read(n))
            put('sources.sh',prev.read('verify.sh'))
        for f in ['transfer78/verify.py','snapshot78.py','results/status78.json','validate_orbits78.py','sym/symmetry.py','test_sound80.py']+['play80/'+n for n in ['build.py','app.js','page.html','engine.js','README.md','testcore.js','testcore.py','webtest.py']]:
            put('work/v77/'+f,(HERE/f).read_bytes())
        put('audit_release80.py',(HERE/'audit_release80.py').read_bytes())
        put('verify.sh',(HERE/'verify80.sh').read_bytes())
        for f in D.glob('*.json*'):
            if f.name.startswith('H8-')or f.name=='summary.json':put('results/'+f.name,f.read_bytes())
        for p in ['Summary-v80.md','All-v80.html','All-v80.csv','Targets-v80.csv','Physical-v80.csv','Openings-v80.csv','Repairs-v80.csv']:
            put(p,(PUB/p).read_bytes())
        put('README.txt','请先阅读 Summary-v80.md。完整复验请在本目录执行 sh verify.sh。生成可实战的单文件网页请执行 python3 -B work/v77/play80/build.py . Play-v80.html。\n'.encode())
        z.writestr('SHA256SUMS',''.join(v+'  '+k+'\n'for k,v in sorted(done.items())))
    out.with_suffix('.part').replace(out)
    print(len(done),'files',out.stat().st_size,flush=True)
if __name__=='__main__':package()
