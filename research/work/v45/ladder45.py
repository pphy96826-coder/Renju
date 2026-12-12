"""Assemble and check a chain of parent strategies under one compatible rank extension."""
from index45 import *
from replay43 import validate
from proof44 import Replay
import itertools
def climb(h,path,label):
    q=moves(path);db=IndexedGraph();ref=Referee();rr=Replay(ref,load_table(h))
    roots={};proofs=[];result=[]
    try:
        require(q[:2].hex()==h and len(q)%2==1,'root')
        original=read(MAIN/(h+'-progress.json'))['ranks']
        ranks=dict(original)
        for n in range(len(q),2,-2):
            require(running(),'stop')
            a=q[:n];p=a[:-1];b=a[-1];order=original.get(board(a).hex(),[])[:4]
            require(len(order)==4 and reachable(p,ref,db.pins) and check_action(ref,p,b),'continuation')
            require(not db.pins.get(board(p)) or db.pins[board(p)][0]==b,'book')
            tests={};children={};new={}
            for w in order:
                c=a+bytes([w]);k=board(c)
                t=roots.get(k)
                if not t:t=db.fetch(rr,c,ranks,False,True)[0]
                if not t:
                    line=ref.ask(c,lines=[],search=True).get('vcf')
                    if line:
                        try:verify(ref,c,dict(path=list(c),nodes=[dict(vcf=line)]),4,ranks,db.pins,35)
                        except ValueError:pass
                        else:t=('v',tuple(line))
                if t:
                    doc=V.plan_json(c,t)
                    sub=required(V,doc)
                    require(all(ranks.get(x,[])[:4]==v for x,v in sub.items()),'child rank')
                    children[w]=t;tests[co(w)]=len(doc['nodes'])
                else:tests[co(w)]=0
            row=dict(after=seq(a),sizes=tests,complete=len(children)==4)
            result.append(row);print(row,flush=True)
            if len(children)!=4:break
            t=('g',b,tuple(order),children);obj=V.plan_json(p,t)
            required_ranks=required(V,obj)
            current=read(MAIN/(h+'-progress.json'))['ranks']
            for k,v in required_ranks.items():
                old=current.get(k,[])
                require(old[:len(v)]==v[:len(old)],'rank clash')
                if len(old)<len(v):new[k]=v
            d=db.put(ref,p,obj,collections.ChainMap(new,current),'ladder45')
            reopened=db.unpack(d,p)
            fresh=Referee()
            try:nodes=verify(fresh,p,reopened,4,collections.ChainMap(new,current),db.pins,35)
            finally:fresh.close()
            req=required(V,reopened)
            require(validate(reopened,req,db.id,35)==d,'digest')
            roots[board(p)]=t
            row.update(nodes=nodes,digest=d.hex(),extra=len(new))
            proofs.append(dict(path=seq(p),graph=reopened,ranks=req,digest=d.hex(),profile=db.id.hex()))
            print('SEALED',seq(p),nodes,len(new),flush=True)
            atomic(A/(label+'.json'),dict(rows=result,proofs=proofs))
        atomic(A/(label+'.json'),dict(rows=result,proofs=proofs))
    finally:ref.close();db.close()
if __name__=='__main__':climb('7060','H8 G9 G7 I9 F7 F9 H9 E6 I6','ladder')
