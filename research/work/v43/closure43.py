"""Bottom-up non-pass subproof extraction over a fixed snapshot.
Run offline with --check, or from puyue-i7-stage with --judge for fresh dual-referee replay.
Does not write to the search graph. A source width is a provenance tag only.
"""
import collections,gzip,hashlib,json,sqlite3,sys,zlib
from pathlib import Path
D=Path(__file__).resolve().parent.parent
def demand(ok,why):
    if not ok:raise ValueError(why)
def digest(v):return hashlib.sha256(v).digest()
def bits(p):return sum(1<<x for x in set(p))
def integer(m):return int.from_bytes(m,'little')
def pos(p):return digest(bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2])))
def js(v):return json.dumps(v,separators=(',',':'),sort_keys=True).encode()
def group(p):return ' '.join(chr(65+x%15)+str(15-x//15) for x in p)
def build(c,profile,width,cap):
    witnesses={};closed={};counters=collections.Counter();zones={}
    for k,e,hit,gap,raw in c.execute('select pos,exclude,hits,missing,lines from zone where profile=?',(profile,)):
        if not integer(gap):zones[k]=(integer(e),integer(hit),raw)
    for h,k,kind,raw,p,v in c.execute("""select w.id,w.pos,w.kind,w.data,p.sample,w.verified from witness w
       join position p on w.pos=p.id where w.profile=? order by length(p.sample) desc,w.id""",(profile,)):
        demand(v and pos(p)==k and h==digest(profile+k+raw),'hash or verification')
        z=json.loads(raw)
        if kind in ('vcf','terminal'):
            witnesses[h]=(k,z,None)
            continue
        if kind!='and':continue
        counters['and_total']+=1
        b=z['black'];a=p+bytes([b]);key=pos(a)
        if key not in zones:continue
        e,hit,_=zones[key]
        if bits(z['order'])!=e or e.bit_count()!=width:continue
        demand(len(set(a))==len(a) and not hit&e and (e|hit)==((1<<225)-1)^bits(a),'white partition')
        children={int(w):bytes.fromhex(j) for w,j in z['children'].items()}
        demand(set(children)==set(z['order']),'frozen children')
        counters['direct']+=1
        if any(j not in witnesses for j in children.values()):continue
        demand(all(witnesses[j][0]==pos(a+bytes([w])) for w,j in children.items()),'board mismatch')
        witnesses[h]=(k,z,key)
        depth=1+max((closed[j][0] if j in closed else 0) for j in children.values())
        closed[h]=(depth,p)
    demand(closed,'no complete subtree')
    counters.update(recursive=len(closed),distinct_boards=len(set(witnesses[h][0] for h in closed)),
                    distinct_after_black=len(set(witnesses[h][2] for h in closed)))
    best=min(closed,key=lambda h:(-closed[h][0],len(closed[h][1]),h))
    if '--witness' in sys.argv:
        best=bytes.fromhex(sys.argv[sys.argv.index('--witness')+1])
        if best not in closed:return None,None
    depth,p=closed[best]
    nodes=[];seen={}
    def walk(h,q):
        k,z,key=witnesses[h]
        demand(pos(q)==k,'transposed position mismatch')
        if h in seen:return seen[h]
        idx=len(nodes);seen[h]=idx;nodes.append(None)
        if key is None:nodes[idx]=z;return idx
        a=q+bytes([z['black']])
        branches={w:walk(bytes.fromhex(j),a+bytes([int(w)])) for w,j in z['children'].items()}
        for line,hexmask in json.loads(zlib.decompress(zones[key][2])):
            mask=int(hexmask,16)
            while mask:
                w=(mask&-mask).bit_length()-1;mask&=mask-1
                demand(str(w) not in branches,'overlapping continuation')
                branches[str(w)]=len(nodes);nodes.append({'vcf':line})
        demand(set(map(int,branches))==set(range(225))-set(a),'incomplete branch')
        nodes[idx]=dict(black=z['black'],white=branches);return idx
    walk(best,p)
    doc=dict(path=list(p),nodes=nodes,from_witness=best.hex(),width_source=width,cap=cap,
        scope='local continuation, all empty White intersections, no pass, black square3_line4')
    example=dict(path=group(p),nodes=len(nodes),and_depth=depth,id=best.hex(),sha256=digest(js(doc)).hex())
    return dict(counts=dict(counters),ids=sorted(x.hex() for x in closed),example=example),doc

def verify(doc,judge=False):
    nodes=doc['nodes'];p=bytes(doc['path']);cap=doc['cap'];seen={};events=[]
    demand(len(p)%2==0 and len(set(p))==len(p) and max(p)<225 and cap==35,'root')
    if judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as v
        from stage import Referee,board,PASS
        pins=v.proof_pins(True)
    def walk(q,i):
        demand(type(i)==int and 0<=i<len(nodes) and len(q)<cap,'bad node')
        if i in seen:
            demand(seen[i]==pos(q),'invalid transposition');return
        seen[i]=pos(q);z=nodes[i]
        if set(z)=={'vcf'}:
            t=z['vcf'];demand(t and len(q)+2*len(t)-1<=cap,'attack length')
            events.append((q,dict(lines=[t]),'vcf',t))
        else:
            t=[z['black']]
            if 'terminal' in z:
                demand(set(z)=={'black','terminal'} and z['terminal']=='B five','terminal')
                events.append((q,dict(black=t[0]),'terminal',1))
            else:
                demand(set(z)=={'black','white'},'branch')
                a=q+bytes(t);wanted=set(range(225))-set(a)
                demand(wanted and set(map(str,wanted))==set(z['white']),'incomplete White')
                events.append((q,dict(black=t[0]),'replies',wanted))
                for w in wanted:walk(a+bytes([w]),z['white'][str(w)])
        if judge:demand(not pins.get(board(q)) or pins[board(q)][0]==t[0],'book')
        for b in t:
            demand(type(b)==int and 0<=b<225 and b not in q and (not judge or v.in_area(b,q)),'black action')
            q+=bytes([b])
    walk(p,0)
    demand(len(seen)==len(nodes),'unreachable')
    if judge:
        r=Referee()
        try:
            for off in range(0,len(events),384):
                rows=events[off:off+384]
                answers=v.ask_many(r,[(q,kw) for q,kw,_,_ in rows])
                for ans,(q,kw,key,val) in zip(answers,rows,strict=True):
                    x=ans.get(key)
                    if key=='replies':
                        demand(x and len(x)==len(val)+1 and set(x)==val|{PASS} and ans.get('terminal')!=1,'illegal action')
                    else:
                        demand(x==val,'dual referee')
                        if key=='vcf':demand(v.vcf_within(r,q,val,cap),'time horizon')
        finally:r.close()
    return len(nodes)
def main():
    db=D/'snapshot.sqlite3';conn=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
    out=dict(snapshot=digest(db.read_bytes()).hex(),profiles={})
    check='--check' in sys.argv;judge='--judge' in sys.argv
    for k,raw in conn.execute('select id,spec from profile order by id'):
        spec=json.loads(raw);w=spec['width']
        if spec['cap']!=35 or w not in (2,4):continue
        demand(digest(raw.encode())==k and spec['mode']=='ranked','profile')
        row,doc=build(conn,k,w,35)
        if doc is None:continue
        n=verify(doc,judge)
        if '--witness' in sys.argv:
            conn.close()
            sys.stdout.buffer.write(js(doc))
            return
        # A missing response at any level must fail fast.
        first=doc['nodes'][0]['white'];key=next(iter(first));val=first.pop(key)
        try:verify(doc)
        except ValueError as e:demand(str(e)=='incomplete White','wrong negative test')
        else:raise ValueError('missing White reply accepted')
        first[key]=val
        name=D/('nopass-from-'+str(w)+'.json.gz')
        if check:demand(gzip.decompress(name.read_bytes())==js(doc),'example changed')
        else:name.write_bytes(gzip.compress(js(doc),mtime=0))
        out['profiles'][str(w)]=row
        print(w,row['counts'],row['example'], 'dual replay' if judge else 'structure',n)
    conn.close()
    demand('--witness' not in sys.argv,'unknown complete witness')
    demand(set(out['profiles'])=={'2','4'},'missing profile')
    path=D/'closure.json'
    if check:demand(json.loads(path.read_bytes())==out,'result mismatch')
    else:
        path.write_bytes(js(out))
        if judge:(D/'closure-dual.json').write_bytes(js(dict(index=digest(js(out)).hex(),examples=2,negative_tests=2)))
if __name__=='__main__':main()

