from wave48 import *
def check(s):
    q=moves(s)
    with unit(q,Forge) as u:
        require(u.admissible(q),'path '+s)
        u.e.reuse_tt=True
        rows,tape=u.e.step(q,18200,3)
        u.e.reuse_tt=False
        z=dict(q=s,rows=rows,tape=len(tape))
        print(s,[(co(v['move']),v['eval'],seq(v['pv'][:8])) for v in rows],flush=True)
        return q.hex(),z
if __name__=='__main__':
    rules()
    paths=[F,F+' G7 E8',F+' G7 E8 H11 F6',F+' G7 E8 H11 C6',G,Y9+' I7 J10 K11',Y9+' G7 J10 I8',T+' I9 H6 G9']
    with mp.get_context('fork').Pool(5,maxtasksperchild=1) as pool:res=pool.map(check,paths)
    atomic(J/'depth.json',dict(res))

