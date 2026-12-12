"""Join exact verified descendants via a fresh parent check. No guessed closure across transpositions."""
from spine46 import *
RECEIPTS=OUT/'receipts'
def verify_root(r,a,t):
    p=a[:-1];b=a[-1];pins=V.proof_pins(True)
    require(len(p)%2==0 and 8<=len(p)<34 and p[7] in root(r),'scope')
    require(reachable(p,r,pins) and V.in_area(b,p) and (not pins.get(board(p)) or pins[board(p)][0]==b),'prefix')
    rs=check_action(r,p,b)
    require(rs and len(rs)==226-len(a) and set(rs)==set(range(226))-set(a),'white domain')
    checks=[];valid=set(map(int,t['subs']))
    for line,mask in t['groups']:
        for w in points(int(mask,16)):
            q=a+bytes([w])
            require(w not in valid and C.admissible(q,line,pins),'overlap or book')
            valid.add(w);checks.append((q,dict(lines=[line])))
    require(valid==set(rs)-{225},'missing White')
    if checks:
        for ans,(q,kw) in zip(V.ask_many(r,checks),checks,strict=True):
            l=kw['lines'][0]
            require(ans.get('vcf')==l and V.vcf_within(r,q,l,35),'line rejected')
    return len(checks)
def save(p,t,n,h,label,receipt):
    top=len(p)==8
    f=PROOFS/(str(p[-1])+'.json') if top else piece_path(p)
    with (M/'install.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX)
        require(live(),'guard')
        if f.exists():
            z=read(f);require(z['digest']==h and z['path']==seq(p),'conflict '+seq(p))
        else:
            dg=pack(t,f.with_suffix('.json.gz'))
            z=dict(path=seq(p),first=co(t['black']),digest=h,via='compose '+label)
            if top:z.update(w=p[-1],coord=co(p[-1]),n=n,raw=dg,checked=True)
            else:z.update(key=board(p).hex(),cap=35,nodes=n,original=read(OUT/'scan.json')['judge'],sha256=dg)
            atomic(RECEIPTS/(h+'.json'),receipt)
            atomic(f,z)
        if not (RECEIPTS/(h+'.json')).exists():atomic(RECEIPTS/(h+'.json'),receipt)
def attempt(r,label,row,test=False):
    a=moves(row['after']);p=a[:-1]
    start=time.monotonic()
    if not test and ((len(p)==8 and p[7] not in absent()) or piece_path(p).exists()):
        print('SKIP',label,seq(p));return
    missing=[];pieces={}
    for w in sorted(row['points']):
        q=a+bytes([w]);f=piece_path(q)
        if not f.exists() and label=='sp11' and w==moves('I8')[0]:
            old=seed(127).get(board(q))
            if old:keep_piece(q,old,'rechecked lifted child')
        if f.exists():pieces[w]=q
        else:missing.append(w)
    if missing:
        print('OPEN',label,len(missing),seq(bytes(missing[:12])));return
    subs={};inputs={};sum_nodes=0
    for w,q in pieces.items():
        z=read(piece_path(q));u=read_piece(q);g=compile_doc(q,u);dg=sha(cl.js(g)).hex()
        same=z['path']==seq(q)
        require(z['nodes']==len(g['nodes']) and (not same or dg==z['digest']),'child mismatch')
        if not same:require(cl.verify(g,True)==z['nodes'],'transposed')
        inputs[str(w)]=dict(path=seq(q),digest=dg,nodes=z['nodes'],replayed=not same)
        subs[str(w)]=u;sum_nodes+=z['nodes']
    t=json.loads(js(dict(black=a[-1],groups=row['groups'],subs=subs)))
    leaves=verify_root(r,a,t)
    doc=compile_doc(p,t);n=cl.verify(doc,False)
    require(n==1+sum_nodes+leaves,'bad size')
    h=sha(cl.js(doc)).hex()
    if test:
        old=read(piece_path(p));require(old['nodes']==n and old['digest']==h and old['via']=='fixed spine','different full replay')
        w=next(iter(doc['nodes'][0]['white']))
        del doc['nodes'][0]['white'][w]
        try:cl.verify(doc,False)
        except ValueError as err:require(str(err)=='incomplete White','invalid negative')
        else:raise ValueError('accepted omission')
    result=dict(after=seq(a),cap=35,nopass=True,nodes=n,digest=h,matching_previous=test,
            fresh_leaves=leaves,inputs=inputs,seconds=round(time.monotonic()-start,3),judge=read(OUT/'scan.json')['judge'])
    save(p,t,n,h,label,result)
    print('MATCH' if test else 'SEALED',label,seq(p),n,result['seconds'],h)
def main():
    ready();RECEIPTS.mkdir(exist_ok=True)
    require(sha(Path('course-proof').read_bytes()).hex()==read(OUT/'scan.json')['judge'],'judge')
    r=Referee()
    try:
        if '--test' in sys.argv:
            for name in ['d7','f6']:attempt(r,name,read(OUT/('map-'+name+'.json')),True)
            return
        tests=[read(t) for t in RECEIPTS.glob('*.json')]
        require({26347,106635}<={row['nodes'] for row in tests if row['matching_previous']},'must test')
        line=read(OUT/'spine.json')['sites']
        for key in ('cross','g6alt','d7alt','h11','counter','h5','h5alt','g4','f5e10','f5d11','i5e10','i5d11','e10','d11','back','g4main','j4','i5','g5','i6'):
            if not (OUT/('map-'+key+'.json')).is_file():continue
            attempt(r,key,read(OUT/('map-'+key+'.json')))
        for z in reversed(line[:3]):attempt(r,'sp'+str(z['black']),z)
        for k,suf in [('alt10','I8 H5 I7 I10'),('i8','I8 H5'),('g8','G8 H6')]:
            q=P7+moves(suf);g,v=inspect(q)
            row=dict(after=seq(q),groups=g,points=v)
            atomic(OUT/('map-'+k+'.json'),row)
            attempt(r,k,row)
        print('REMAINING',seq(bytes(absent())))
    finally:r.close()
if __name__=='__main__':
    with (OUT/'join.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()


