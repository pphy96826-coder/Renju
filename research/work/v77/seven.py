"""Advance only the seven established openings, beginning at the selected v75 actions."""
from grid import *
sys.path.insert(0,str(HERE.parent/'v75'))
from reach import colored,area,mask,bits,ALL,read as read75
from sweep import PINS
from reference import completions,judge,OK,FIVE,FIVE_AT,LINES
from fast import quiet
TAG=('H11','G11','F10','G10','H10','G9','H9')
def get_scope():
    d=read(HERE.parent/'v75/results/frontier.json.gz')['nodes']
    return {int(j):(bytes.fromhex(h),int(m,16))for j,(h,m,d)in d.items()if int(m,16)and cell(bytes.fromhex(h)[1])in TAG}
E=get_scope()
need(len(E)==941 and sum(m.bit_count()for p,m in E.values())==30077,'scope')
ROOTS={cell(p[1]):p for p,m in E.values() if len(p)==3}
def group(q):return cell(q[1])
def query(q,d,cap,s,lock=-1,prep=False):
    lib=quiet._library().prepare76 if prep else fast._library().solve76
    x=lib(q,len(q),d,cap,lock,s)
    if not x:return None,0
    z=json.loads(x)
    return z.get('nodes'),z['stats']['ticks']
def act(job):
    q,lock=job
    cost=0
    for d,c,s in ((17,180000,9),(19,1200000,13),(19,2100000,14)):
        r,ticks=query(q,d,c,s,lock)
        cost+=ticks
        if r:return [q.hex(),r,cost]
        if ticks<300 and d==19:break
    return [q.hex(),None,cost]
def opening_moves():
    from reach import Origin
    f=Origin()
    rows=[]
    for j,(p,m)in E.items():
        need(f.parents[f.order[j]]==p,'id')
        rows.append([j,p.hex(),f.ranks[f.order[j]],[[w,list(f.choices.get(colored(p+bytes([w])),{}))]for w in bits(m)]])
    dump(OUT/'chosen.json.gz',rows)
def original():
    choices=defaultdict(list)
    for j,h,ws,edges in read(OUT/'chosen.json.gz'):
        p=bytes.fromhex(h)
        for w,bs in edges:
            q=p+bytes([w])
            choices[q]=bs
    return choices
def launch(n):
    choice=original();t=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        for g in TAG:
            start=time.monotonic();jobs=[]
            for q,bs in choice.items():
                if group(q)!=g or len(q)==4:continue
                pin=PINS.get(colored(q),-1)
                if bs and pin<0:continue
                jobs.append((q,pin))
            z=list(pool.imap_unordered(act,jobs,chunksize=2))
            dump(OUT/('pass-'+g+'.json.gz'),z)
            print(g,len(jobs),sum(bool(a[1])for a in z),sum(a[2]for a in z),round(time.monotonic()-start,1),round(time.monotonic()-t,1),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='init':opening_moves()
    else:launch(int(sys.argv[1]))
