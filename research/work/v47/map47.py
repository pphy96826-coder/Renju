from piece47 import *
LM=moves(mainrow('left')['after']);RM=moves(mainrow('right')['after'])
MAPS={'c6':LM+moves('C6 D7'),'g10':RM+moves('G10 F12'),'i8':RM+moves('I8 E11'),
      'g11':RM+moves('I8 E11 G11 E10'),'short':RM+moves('G10 G12')}
MAPS['c6r']=MAPS['g10']+moves('C6 D7')
MAPS['d7r']=MAPS['g10']+moves('D7 C6')
MAPS['f12r']=MAPS['g11']+moves('H10 F12')
MAPS['trans']=MAPS['c6']+moves('F6 G6')
MAPS['j8']=MAPS['f12r']+moves('J8 K7')
MAPS['k7']=MAPS['f12r']+moves('K7 J8')
MAPS['b6']=MAPS['c6r']+moves('B6 D6')
MAPS['d6']=MAPS['c6r']+moves('D6 B6')
def exact(q):
    r=Referee();b=Batch()
    try:
        require(go() and reachable(q[:-1],r,b.pins),'prefix')
        g,ws=b.block(q,offers(q),budget=7,rescue=24)
        verify_root(r,q,dict(groups=g,subs={str(w):None for w in ws}))
        return dict(after=seq(q),points=ws,groups=g)
    finally:b.close();r.close()
def keypath(k):return HOME47/('map-'+k+'.json')
def getmap(k):
    f=keypath(k)
    if not f.exists():
        r=exact(MAPS[k]);atomic(f,r)
    r=read(f);require(moves(r['after'])==MAPS[k],'changed site')
    return r
def gaps(k):
    z=getmap(k);q=moves(z['after'])
    m=missing47(z);return m,len(z['points'])-len(m),len(z['points'])
def batch(keys,name,workers,seconds,scale=1):
    tasks=[]
    for k in keys:
        z=getmap(k);a=moves(z['after']);m=missing47(z)
        ms=sorted(m,key=lambda w:V.rate(w,a),reverse=True)
        print(k,seq(a[15:]),len(m),flush=True)
        for w in ms:
            q=a+bytes([w]);tasks.append((q,'',seconds,scale))
    run47(name,tasks,workers)
if __name__=='__main__':
    if sys.argv[1]=='seed':
        tasks=[]
        for k in ['c6','g10','g11']:
            z=getmap(k);q=MAPS[k]
            for w in moves('A15 H10 I11 G12 M8'):
                if w in z['points']:tasks.append((q+bytes([w]),'',35,1))
        for k in ['i8','short']:
            for w in getmap(k)['points']:
                if k=='i8' and w==moves('G11')[0]:continue
                tasks.append((MAPS[k]+bytes([w]),'',48,1))
        run47('seed',tasks,7)
    else:batch(sys.argv[5:],sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))



