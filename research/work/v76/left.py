from speed import *
def left(names):
    seen=known(names)
    for j,(p,m) in sorted(E.items(),reverse=True):
        ws=[w for w in bits(m)if (j,w) not in seen]
        if ws: print(j,seq(p),len(ws),' '.join(map(cells,ws[:12])))
    print('solved',len(seen))
if __name__=='__main__':left(['trial','wave','speed','last'])
