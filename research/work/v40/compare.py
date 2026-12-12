"""Paired comparison on identical, already frozen width-four positions."""
import sys,os,json,time,tempfile,random
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import source_h8_rapfi_cert_v20 as N
from stage import moves,board,Referee,check_action
from focus_v1 import seq
import transfer as TX
from coverage import BASE,require,atomic,scoped_room
RUN=V.RUN
def cases(folder):
    rng=random.Random(4015)
    f=folder/'cases.json'
    if f.is_file():return json.loads(f.read_text())
    out=[];index=json.loads((BASE/'extended.json').read_text())['rows']
    for w in [97,96,82,81]:
        root=bytes([112,w]);live=json.loads((RUN/(root.hex()+'-progress.json')).read_text())
        require(live['width']==4 and live['max_ply']==35,'width 4 snapshot only')
        seen=set()
        def record(a,group):
            k=board(a);order=live['ranks'].get(k.hex(),[])[:4]
            if len(order)!=4 or k in seen:return False
            if not V.valid(a) or any(m in a or not V.in_area(m,a) for m in order):return False
            seen.add(k);out.append((a.hex(),order,group))
            return True
        for z in index:
            if z['path'].startswith(root.hex()):record(bytes.fromhex(z['path']),'overlap')
        pts=[bytes.fromhex(k)+bytes([m]) for k,obj in live['paths'].items() for m in obj['black']]
        rng.shuffle(pts);n=0
        for a in pts:
            if record(a,'recent'):n+=1
            if n>=100:break
    atomic(f,out)
    return out
def main():
    require(scoped_room(),'STOP or disk')
    idx=TX.load_index(V);new=TX.make_search(V,V.Search,idx)
    test=BASE/'compare';test.mkdir(exist_ok=True)
    jobs=cases(test)
    print('boards',len(jobs))
    os.environ['RENJU_ADAPTIVE_V26']='1'
    referee=Referee();report={}
    try:
        for tag,cls in [('baseline',V.Search),('transfer',new)]:
            checked={};log={}
            for w in [97,96,82,81]:
                root=bytes([112,w])
                with tempfile.TemporaryDirectory(dir=test) as td:
                    V.RUN=N.STATE=Path(td)
                    s=cls(root,4,240,430)
                    s.trace=Path(td)/'trace.json'
                    try:
                        for h,order,group in jobs:
                            if not h.startswith(root.hex()):continue
                            a=bytes.fromhex(h)
                            if tag=='baseline':
                                require(set(order)<=set(check_action(referee,a[:-1],a[-1]) or []),'bad legal set')
                            start=time.monotonic()
                            out=s.cheap_children(a,order)
                            out={m:t for m,t in out.items() if s.short_leaf(a+bytes([m]),t)}
                            wall=time.monotonic()-start
                            cnt=log.setdefault(group,Counter())
                            cnt.update(dict(boards=1,seconds=wall,total=len(order),solved=len(out),new2=sum(m in out for m in order[2:]),all_four=int(len(out)==4)))
                            require(set(out)<=set(order),'unexpected child')
                            for m,t in out.items():
                                q=a+bytes([m]);g=V.plan_json(q,t)
                                V.verify_phase(referee,g,q,4,s.frozen,s.h,max_ply=35)
                                checked[q.hex()]=g['nodes'][0]
                        if tag=='transfer':
                            require(s._check(moves('H8 G9 G7 I9 F7 F9 H9 H7 G8 I10 G6 I11 I8 I12 I13 F8 E6 D5 G4 G5 E7 D7 E5 J12 H10 A15'),[(109,93)])==('v',(109,)),'prefix regression')
                            require(not s._check(root,[(112,)]),'occupied')
                            require(not s._check(root,[(224,)]),'outside')
                    finally:s.done()
            report[tag]=log
            atomic(test/(tag+'.json'),checked)
            print(tag,log,flush=True)
        old=set(json.loads((test/'baseline.json').read_text()));newkeys=set(checked)
        report['lost']=len(old-newkeys);report['added']=len(newkeys-old)
        print('lost',len(old-newkeys),'added',len(newkeys-old))
        atomic(test/'results.json',report)
    finally:referee.close()
if __name__=='__main__':main()
