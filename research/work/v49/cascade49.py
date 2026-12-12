"""Bottom-up promotion requires every new White obligation. Emit a forest of independently replayed maximal subgraphs."""
from shards49 import *
from width49 import validate8
def rt(q):return q[:2].hex(),board(q)
def leaf(z):
    if 'vcf' in z:return ('v',tuple(z['vcf']))
    require(z.get('terminal')=='B five','unsupported leaf');return ('t',z['black'])
class Forest:
    def __init__(self,m,all_done=True):
        tasks,indices,leaves,self.roots=feed(m)
        self.rows=gather(tasks);self.all=len(tasks)
        if all_done:require(len(self.rows)==len(tasks),'unfinished extraction')
        self.trees={k:leaf(z) for k,z in leaves.items()};self.paths={};self.source={};self.initial=set(self.trees)
        self.actions={};self.ordered={};self.ready={};self.extras=set();self.rank={}
        self.stats=defaultdict(Counter)
        for (h,_),r in self.rows.items():
            p=bytes.fromhex(r['p']);a=p+bytes([r['b']])
            self.rank[(h,board(a))]=r['ord']
            for w,z in r['leaves'].items():
                q=a+bytes([int(w)])
                if rt(q) not in self.trees:self.trees[rt(q)]=leaf(z)
        for h,g in self.roots.items():
            seen=set()
            def walk(p,i):
                if i in seen:return
                seen.add(i)
                z=g['nodes'][i]
                if 'white' not in z:return
                k=rt(p);self.paths[k]=p
                self.actions[k]=z['black'];self.ordered[k]=z['order'];self.source[k]=indices[h,i]
                for w in z['order']:walk(p+bytes([z['black'],w]),z['white'][str(w)])
            walk(bytes(g['path']),0)
    def include(self,record):
        p=bytes.fromhex(record['p']);k=rt(p);b=record['b'];a=p+bytes([b]);wk=rt(a)
        require(len(record['ord'])==8 and self.rank.get(wk,record['ord'])==record['ord'],'auxiliary rank split')
        self.rank[wk]=record['ord']
        if k not in self.paths:
            self.paths[k]=p;self.source[k]=wk;self.actions[k]=b;self.ordered[k]=record['ord'][:4];self.extras.add(k)
        else:require(self.actions[k]==b,'action collision')
    def top(self):
        for r in read(J8/'top.json')['roots']:self.include(r)
        for row in read(J8/'openings.json')['targets']:
            if row['candidates']:self.include(row['candidates'][0])
    def propagate(self):
        self.ready={};self.gaps={};self.stats=defaultdict(Counter);children=set()
        for k,p in sorted(self.paths.items(),key=lambda e:-len(e[1])):
            h=k[0];c=self.stats[h];c['parents']+=1
            if k in self.trees and self.trees[k][0]!='g':c['shortcut']+=1;continue
            ws=self.rank.get(self.source[k],[])
            if not ws:c['unranked']+=1;continue
            require(len(ws)==8 and ws[:4]==self.ordered[k],'order drift')
            b=self.actions[k];a=p+bytes([b]);need={w:rt(a+bytes([w])) for w in ws}
            missing=[w for w in ws if need[w] not in self.trees]
            if missing and k in self.trees:
                # A verified repair returned to this board by a different sequence.
                # Do not demand the original Black action as well as the proven alternative.
                alt=self.trees[k]
                require(alt[0]=='g' and len(alt[2])==8 and self.rank[rt(p+bytes([alt[1]]))]==list(alt[2]),'unbound repair')
                self.ready[k]=alt;c['closed']+=1;c['alternative']+=1
                continue
            if missing:
                self.gaps[k]=missing;c['open']+=1;c['holes']+=len(missing);c['one']+=int(len(missing)==1)
                continue
            t=('g',b,tuple(ws),{w:self.trees[v] for w,v in need.items()})
            self.trees[k]=t;self.ready[k]=t;children.update(need.values());c['closed']+=1
        # Retain open tasks only if a pending root still needs them.
        stack=[k for k,p in self.paths.items() if len(p)==2 and k in self.gaps];active=set()
        while stack:
            k=stack.pop()
            if k in active:continue
            active.add(k);a=self.paths[k]+bytes([self.actions[k]])
            for w in self.gaps[k]:
                j=rt(a+bytes([w]))
                if j in self.gaps:stack.append(j)
        self.bypassed={}
        for k in set(self.gaps)-active:
            old=self.gaps.pop(k);self.bypassed[k]=old
            c=self.stats[k[0]];c['open']-=1;c['one']-=int(len(old)==1);c['holes']-=len(old);c['bypassed']+=1
        require(not set(self.gaps).intersection(self.trees),'double classification')
        self.maximal=sorted(set(self.ready)-children,key=lambda k:(len(self.paths[k]),self.paths[k]))
    def frontier(self):
        todo=defaultdict(list)
        for k,miss in self.gaps.items():
            a=self.paths[k]+bytes([self.actions[k]])
            for w in miss:
                q=a+bytes([w]);j=rt(q)
                if j not in self.paths:todo[j].append((q,len(miss),len(a)))
        return [min(v,key=lambda x:(x[1],x[2],x[0]))[0] for j,v in sorted(todo.items(),key=lambda x:(min(r[1] for r in x[1]),-len(x[1]),min(r[2] for r in x[1]),x[0]))]
def replay_batch(pair):
    i,batch=pair;u=Referee();proofs=[];profile=bytes.fromhex(profile8)
    try:
        for k in batch:
            require(live8(),'stopped')
            p=graph8.paths[k];g=V.plan_json(p,graph8.ready[k]);used=required(V,g)
            require(all(graph8.rank[(k[0],bytes.fromhex(key))]==ws for key,ws in used.items()),'unfrozen order')
            n=verify(u,p,g,8,used,pins,35)
            proof=validate8(g,used,profile,35).hex()
            proofs.append(dict(graph=g,digest=proof,nodes=n))
    finally:u.close()
    blob=gzip.compress(js(proofs).encode(),compresslevel=4,mtime=0)
    f=sha(blob).hex()+'.json.gz'
    tmp=target8/(f+'.tmp');tmp.write_bytes(blob);tmp.replace(target8/f)
    return dict(index=i,file=f,proofs=len(proofs),nodes=sum(x['nodes'] for x in proofs))
def publish(graph,dest,nproc=14,balanced=False):
    global graph8,pins,target8,profile8
    graph8=graph;pins=V.proof_pins(True);target8=dest;profile8=ident8()
    dest.mkdir(exist_ok=True)
    require(not (dest/'index.json').exists(),'already published')
    batches=[(i,graph.maximal[i:i+110]) for i in range(0,len(graph.maximal),110)]
    if balanced and batches:
        # Bound the longest replay by distributing larger proofs first.
        groups=[[] for _ in range(min(len(graph.maximal),nproc*3))]
        loads=[0 for _ in groups];weights={}
        for k in graph.maximal:weights[k]=len(V.plan_json(graph.paths[k],graph.ready[k])['nodes'])
        for k in sorted(graph.maximal,key=lambda k:-weights[k]):
            i=loads.index(min(loads));groups[i].append(k);loads[i]+=weights[k]
        batches=list(enumerate(groups))
        print('BALANCED',sum(loads),min(loads),max(loads),flush=True)
    print('FOREST',len(graph.paths),len(graph.ready),len(graph.maximal),len(graph.gaps),dict(graph.stats),flush=True)
    todo=graph.frontier()
    atomic(dest/'frontier.json',dict(paths=[q.hex() for q in todo],stats=graph.stats,missing=len(todo)))
    start=time.monotonic()
    with mp.get_context('fork').Pool(nproc,maxtasksperchild=8) as pool:
        rows=[]
        for i,res in enumerate(pool.imap_unordered(replay_batch,batches,chunksize=1)):
            rows.append(res)
            if i%15==0:print('REPLAY',i+1,len(batches),round(time.monotonic()-start,2),flush=True)
    rows.sort(key=lambda x:x['index']);keys=sum(x['proofs'] for x in rows)
    require(keys==len(graph.maximal),'incomplete replay')
    doc=dict(profile=profile8,ranked=len(graph.rank),expanded=len(graph.ready),roots=keys,
             pending=len(graph.gaps),frontier=len(todo),nodes=sum(x['nodes'] for x in rows),parts=rows,
             seconds=time.monotonic()-start,stats=graph.stats,utc=time.strftime('%F %T UTC',time.gmtime()))
    atomic(dest/'index.json',doc);print('VERIFIED',keys,doc['nodes'],doc['seconds'],flush=True)
if __name__=='__main__':
    m,_=guard8()
    graph=Forest(m);graph.top();graph.propagate();publish(graph,J8/'base')


