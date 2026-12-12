"""Create one persistent obligation per empty point of a non-forcing Black continuation."""
from pieces46 import *
TABLE={'h11':SITES['h11']+' H11','f6':SITES['h11']+' H11 G6 F6','i6':'G8 H6 H7 I6','i11':'I8 G8 I10 I11','e10':'G8 H6 H7 I6 D11 E10','d11':'G8 H6 H7 I6 E10 D11'}
TABLE['d7']=TABLE['f6']+' F10 D7'
TABLE.update(h5='I8 H5 I7 I6',h5alt='I8 H5 I7 I10 G8 I6',d7alt=TABLE['h11']+' H12 D7',g6alt=TABLE['h11']+' F6 G6')
TABLE['counter']=TABLE['h5']+' I10 I11'
TABLE['cross']=TABLE['g6alt']+' H12 D7'
TABLE['g5']=TABLE['i6']+' G6 G5'
TABLE['i5']=TABLE['i6']+' G6 I5'
for k in ('e10','d11'):
    TABLE['i5'+k]=TABLE[k]+' G6 I5'
    TABLE['f5'+k]=TABLE[k]+' G6 I5 J4 F5'
TABLE['g4']=TABLE['f5e10']+' G5 G4'
TABLE['j4']=TABLE['i5']+' J4 F5'
TABLE['g4main']=TABLE['j4']+' G5 G4'
TABLE['back']=TABLE['g4main']+' E10 D11'
def inspect(q):
    r=Referee();b=Batch()
    try:
        require(q[7] in root(r),'bad prefix')
        for i in range(8,len(q),2):
            prefix=q[:i];m=q[i];pin=b.pins.get(board(prefix))
            require(V.in_area(m,prefix) and (not pin or pin[0]==m),'book')
            require(set(check_action(r,prefix,m))==set(range(226))-set(q[:i+1]),'illegal action')
        return b.block(q,offers(q))
    finally:b.close();r.close()
def one(w):
    if not live():return
    p=site+bytes([w]);f=piece_path(p)
    if f.exists():return 0,read(f)['nodes']
    errors=collections.Counter();start=time.monotonic();n=0;via=None
    for donor,t in donors:
        if time.monotonic()-start>limit or not live():break
        try:
            v=fit(p,t)
            n=keep_piece(p,v,label+' transfer '+co(donor));via=co(donor);break
        except ValueError as e:errors[str(e)]+=1
    if not n and live() and adapt:
        C.init();b=Batch()
        try:
            s=Flow(b,patterns)
            v=s.run(p,adapt)
            if v:
                try:n=keep_piece(p,v,label+' repair');via='dynamic'
                except ValueError as e:errors[str(e)]+=1
        finally:b.close();C.judge.close()
    atomic(folder/(str(w)+'.json'),dict(move=co(w),via=via,nodes=n,elapsed=time.monotonic()-start,errors=dict(errors)))
    return 1,n
def origin(label):
    return P7+moves(TABLE[label])
def status(label):
    a=origin(label);row=read(OUT/('map-'+label+'.json'))
    fs=[piece_path(a+bytes([w])) for w in row['points']]
    missing=[w for w,f in zip(row['points'],fs) if not f.exists()]
    return missing,len(fs)-len(missing),sum(read(f)['nodes'] for f in fs if f.is_file())
def gather(label):
    a=origin(label);groups,points0=inspect(a)
    d=dict(after=seq(a),groups=groups,points=points0)
    path=OUT/('map-'+label+'.json')
    if path.exists():require(read(path)==d,'domain change')
    else:atomic(path,d)
    return points0
if __name__=='__main__':
    ready()
    label=sys.argv[1];site=origin(label)
    with (OUT/(label+'.lock')).open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        avail=gather(label);limit=float(sys.argv[2]);adapt=float(sys.argv[3]);workers=int(sys.argv[4])
        data=[]
        for w in avail:
            p=site+bytes([w]);file=piece_path(p)
            if file.exists():data.append((read(file)['nodes'],w,read_piece(p)))
        data.sort(key=lambda x:x[0])
        donors=[(w,t) for n,w,t in data[:8]]
        require(donors,'no verified strategy')
        patterns=collections.defaultdict(lambda:collections.defaultdict(set))
        def visit(p,u):
            if 'subs' not in u:return
            k=bytes(sorted(p[::2]));z=patterns[k][u['black']]
            for line,m in u['groups']:z.add(tuple(line))
            for w,t in u['subs'].items():visit(p+bytes([u['black'],int(w)]),t)
        for n,w,t in data:visit(site+bytes([w]),t)
        patterns={k:{m:list(v) for m,v in d.items()} for k,d in patterns.items()}
        folder=OUT/sys.argv[5];folder.mkdir(exist_ok=False)
        jobs=sorted([w for w in avail if not (label=='d7' and w==124) and not piece_path(site+bytes([w])).exists()],key=lambda w:V.rate(w,site),reverse=True)
        print('START',label,len(jobs),[(co(w),n) for n,w,_ in data][:8],flush=True)
        start=time.monotonic();solved=nodes=0
        with mp.get_context('fork').Pool(workers,maxtasksperchild=24) as pool:
            for i,z in enumerate(pool.imap_unordered(one,jobs,chunksize=1),1):
                if z is None:break
                new,n=z
                solved+=int(bool(n));nodes+=n
                if i%24==0 or i==len(jobs):print('PROGRESS',label,i,solved,nodes,round(time.monotonic()-start,2),flush=True)
        m,c,n=status(label)
        print('END',c,n,len(m),seq(bytes(m[:32])))








