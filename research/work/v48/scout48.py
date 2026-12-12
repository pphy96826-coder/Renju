from rank48 import *
def targets():
    return list(dict.fromkeys(moves(x+' '+b+' '+w) for x,row in read(J/'starts.json').items() for b,ws in row.items() for w in ws))
def test(q):
    with unit(q) as u:
        require(u.admissible(q),'target')
        hits=u.g.options(q,1)
        rows,tape=u.e.step(q,2300,3)
        z=dict(q=seq(q),prior=len(hits),rows=rows,tape=len(tape))
        print(seq(q),z['prior'],[(co(x['move']),x['eval']) for x in rows[:2]],len(tape),flush=True)
        return q.hex(),z
if __name__=='__main__':
    rules()
    with mp.get_context('fork').Pool(13,maxtasksperchild=5) as pool:r=pool.map(test,targets(),chunksize=1)
    atomic(J/'scout.json',dict(r))

