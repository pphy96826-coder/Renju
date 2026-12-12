"""Only continue the remaining F11 branch, preserving earlier complete proofs."""
from branches51 import *
def main():
    guard();f=warm();guide50.library=Rich(f.trees)
    base='../solver-v51/';d=read(HOME51/'early-stage7/index.json')
    pairs=chosen([('F10','F11')])
    require(set(d['todo'])=={p.hex() for p,_ in pairs if co(p[-1])=='G8'},'different residual')
    labels=list(d['labels']);load50(f,labels)
    for j,(sec,ms) in enumerate([(19,4150),(20,4500),(22,5000)]):
        guard();q=schedule(d,labels,sec,ms,46)
        if not q:break
        name=f'late-work{j}';runbatch(f,name,q,sec,ms,10,True);labels.append(base+name)
        d=stage(f,pairs,labels,base+f'late-stage{j}')
        if not d['todo']:break
    print('END LATE',j,flush=True)
if __name__=='__main__':main()
