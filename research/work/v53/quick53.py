"""Within a White-6 task, try proved stronger replies at the next White sibling before querying again."""
from base53 import *
from pilot50 import pick,score
class Quick(DeepChoices):
    def task50(self,p,sec,ms):
        self.reuse=[];self.tried=set()
        x=super().task50(p,sec,ms);x['sibling']=self.reuse
        return x
    def solve(self,p,end):
        opt=seeds[rt(p)]
        return self.play(p,end,opt.get('pv',[]),None,0,opt['b'])
    def play(self,p,end,pv,donor,depth,first=None):
        t=self.lookup(p)
        if t:return t
        if time.monotonic()>=end or depth>6 or len(p)>=34 or V.extends_white_five(p):return
        def attempt(b,other,origin):
            k=rt(p)
            if time.monotonic()>=end or (k,b) in self.tried:return
            self.tried.add((k,b));d=self.tryaction(p,b,17-2*depth)
            if not d:return
            if d.get('terminal'):z=('t',b)
            else:
                if len(d['miss'])>4:return
                children={};recent=None
                for w in d['ws']:
                    q=p+bytes([b,w]);child=self.lookup(q)
                    if not child:
                        via=None
                        if other and other[0]=='g' and other[1]==b and w in other[3]:via=other[3][w]
                        variation=pv[2:] if len(pv)>1 and pv[0]==b and pv[1]==w else []
                        if recent:
                            self.counts['same_parent_trial']+=1
                            child=self.play(q,end,variation,recent[1],depth+1)
                            if child and child[0]=='g' and child[1]==recent[1][1]:
                                self.reuse.append(dict(parent=p.hex(),b=b,order=d['ws'],donor=recent[0],target=w,move=child[1]))
                                self.counts['retained_move']+=1
                        else:child=self.play(q,end,variation,via,depth+1)
                    if not child:return
                    children[w]=child
                    if child[0]=='g':recent=(w,child)
                z=('g',b,tuple(d['ws']),children)
            self.memo[k]=z;self.counts['won_'+origin]+=1;return z
        if first is not None:return attempt(first,None,'seed')
        if donor and donor[0]=='g':
            z=attempt(donor[1],donor,'sibling')
            if z:return z
        if pv:
            z=attempt(pv[0],None,'line')
            if z:return z
        if time.monotonic()+.1>end:return
        hits=self.query(p,460 if depth<=1 else 260,2)
        if hits:
            for r in sorted(self.native.last_rows,key=score)[:2]:
                pv=r.get('pv') or []
                z=attempt(r['move'],None,'native')
                if z:return z
def run():
    global seeds
    f=warm53(False)
    known=read(HOME53/'six-progress.json')
    used=set()
    for file in HOME53.glob('six-work*/plan.json'):
        used.update(rt(bytes.fromhex(h)[:6]) for h in read(file)['tasks'])
    skip={moves(p) for p in ('H8 E11 H9 F11','H8 F10 J8 E9','H8 G9 G7 H10','H8 E11 H9 D10','H8 H11 H6 F9','H8 H11 H6 G12')}
    jobs=[];seeds={}
    for row in read(HOME53/'six.json')['rows']:
        q=bytes.fromhex(row['p'])
        if not row['options'] or rt(q) in used or q[:4] in skip:continue
        z=pick(row)
        if z['estimate']<=17 and len(z['miss'])<=3:
            jobs.append(q);seeds[rt(q)]=z
    print('SHORT',len(jobs),flush=True)
    solve50.Adaptive=Quick;label=str(HOME53/'quick')
    if jobs:
        work(f,label,jobs,{},7,450,4)
        hits=list(pack(label))
        print('DONE QUICK',sum(x['closed'] for x in hits),sum(len(x['sibling']) for x in hits),flush=True)
if __name__=='__main__':run()

