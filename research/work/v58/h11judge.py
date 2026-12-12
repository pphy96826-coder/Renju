"""Verify every assigned edge with the original referee. Only a complete bottom-up AND may be reported."""
from h11survey import *
from stage import Referee,check_action,PASS
folder=D/'h11-full'
dest=D/'h11-judge'
def unpack(i):
    k=folder/(str(i)+'.gz');raw=k.read_bytes()
    require(sha(raw)==index['parts'][i],'stale part')
    return json.loads(gzip.decompress(raw))
def process(job):
    r=Referee();n=Counter();entries=[]
    try:
        for i,blocks,links,openw,counter in job:
            require(live(),'stop')
            p=starts[i];z=g['nodes'][i];b=z['black'];a=p+bytes([b]);k=board(p)
            require(V.valid(p) and not V.extends_white_five(p) and len(a)<=33 and V.in_area(b,p) and
                    (k not in pins or pins[k][0]==b),'illegal start')
            full=set(range(225))-set(a)
            rr=check_action(r,p,b)
            require(rr and len(rr)==len(full)+1 and set(rr)==full|{PASS},'replies')
            n['white']+=len(full);n['branches']+=1
            if counter is not None:
                require(counter in full and V.extends_white_five(a+bytes([counter])),'unconfirmed counter')
                entries.append([i,[],[],sorted(full),counter]);n['counter']+=1;continue
            used=set(openw);require(len(used)==len(openw) and used<=full,'open')
            for w,j in links:
                q=a+bytes([w])
                require(w not in used and w in full and j==z['white'].get(str(w)) and
                        board(q)==board(starts[j]),'link')
                used.add(w)
            todo=[];requests=[];accepted=[]
            for line,h in blocks:
                mask=int(h,16);require(0<mask<1<<225 and line and len(a)+2*len(line)<=35,'bad proposal')
                while mask:
                    w=(mask&-mask).bit_length()-1;mask^=1<<w
                    require(w in full and w not in used,'overlap')
                    used.add(w);q=a+bytes([w]);key=board(q)
                    if not admissible(q,line) or (key in pins and pins[key][0]!=line[0]):
                        openw.append(w);n['excluded']+=1;continue
                    todo.append((w,q,line));requests.append((q,{'lines':[line]}))
            require(used==full,'incomplete coverage')
            ans=V.ask_many(r,requests)
            require(len(ans)==len(todo),'truncated replies')
            verified=defaultdict(int)
            for (w,q,line),reply in zip(todo,ans):
                require('error' not in reply,'referee error')
                if reply.get('vcf')==line and V.vcf_within(r,q,line,35):
                    verified[tuple(line)]|=1<<w;n['accepted']+=1
                else:openw.append(w);n['rejected']+=1
            n['missing']+=len(openw);n['linked']+=len(links)
            entries.append([i,[[list(t),hex(h)] for t,h in verified.items()],links,sorted(openw),None])
    finally:r.close()
    return entries,n
def main():
    global index,starts,g,pins
    index=json.loads((folder/'index.json').read_bytes());g=source();starts=paths(g)
    require(index['id']==ID and index['source']==SOURCE and live(),'scope')
    dest.mkdir(exist_ok=True)
    pins=V.proof_pins(True);r=Referee()
    try:require(67 in check_action(r,b'',112),'opening')
    finally:r.close()
    t=time.monotonic();batches=[unpack(i) for i in range(len(index['parts']))];allrows=[];stats=Counter();digests=[]
    require(sorted(x[0] for rows in batches for x in rows)==sorted(starts),'ids')
    with mp.get_context('fork').Pool(12) as pool:
        jobs={}
        for i,rows in enumerate(batches):
            if not (dest/(str(i)+'.gz')).exists():jobs[i]=pool.apply_async(process,(rows,))
        for i,rows in enumerate(batches):
            require(live(),'STOP')
            out=dest/(str(i)+'.gz')
            if i in jobs:
                result,counts=jobs[i].get()
                save(out,gzip.compress(js(dict(rows=result,stats=counts,src=index['parts'][i])),mtime=0))
            raw=out.read_bytes();data=json.loads(gzip.decompress(raw))
            require(data['src']==index['parts'][i] and [r[0] for r in data['rows']]==[r[0] for r in rows],'cache')
            stats.update(data['stats']);allrows+=data['rows'];digests.append(sha(raw))
            if i%10==0:print('JUDGED',i,len(allrows),stats['accepted'],stats['rejected'],time.monotonic()-t,flush=True)
    roots,solved,counts,miss=plan(allrows,starts)
    require(len(allrows)==len(starts) and counts['tactical']==stats['accepted'] and stats['white']==index['stats']['white'],'summary mismatch')
    data=dict(id=ID,source=SOURCE,profile='H11 following H8; every empty White point, no pass; Black square3_line4; 35 ply',
        driver=sha(Path(V.__file__).read_bytes()),referee=sha(Path('course-proof').read_bytes()),
        stats=stats,parts=digests,roots=roots,solved=sorted(solved),seconds=time.monotonic()-t)
    save(dest/'index.json',js(data))
    print('VERIFIED H11',stats,len(solved),len(roots),Counter(len(starts[j]) for j in roots),time.monotonic()-t,flush=True)
if __name__=='__main__':main()
