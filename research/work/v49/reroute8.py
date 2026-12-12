from branch8 import *
def scout(p):
    with tempfile.TemporaryDirectory(dir=J8) as td:
        n=RecoveryNative(Path(td)/'probe');n.e.game_ply_cap=35
        try:
            rows,tape=n.step(p,4500,5)
            print(seq(p),[(co(x['move']),x['eval'],seq(x['pv'][:5])) for x in rows],flush=True)
            return dict(path=p.hex(),rows=rows)
        finally:n.close()
if __name__=='__main__':
    guard8()
    paths=list(dict.fromkeys(LINES[i][:j] for i in range(3) for j in (8,10,12,14,16)))
    with mp.get_context('fork').Pool(9) as pool:rows=pool.map(scout,paths)
    atomic(J8/'routes.json',rows)
