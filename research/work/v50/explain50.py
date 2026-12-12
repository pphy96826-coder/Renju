"""Export observed transfers from the paired experiment. Source boards are sets, not invented histories."""
from guide50 import *
from transfer50 import sorted_bytes,bits
def examples():
    f=faster();lib=Library(f.trees);out=[]
    for label in ['guided-a','guided-b']:
        for x in pack(label):
            c=x['counts']
            if not c.get('before_engine'):continue
            p=bytes.fromhex(x['path']);order=f.rank[rt(p[:-1])][:8];r=x['proofs'][0]
            g=r['graph'];root=g['nodes'][0]
            b0=root['black'] if 'black' in root else root['vcf'][0]
            matches=[]
            for mode,i,b,src,t in lib.proposals(p,order):
                if not c.get('won_'+mode) or c.get('donor',-1)!=src or b!=b0 or bool(i)!=bool(c.get('won_rotated')):continue
                bt=sorted_bytes(p[::2].translate(D4[i]))
                for m,h,tree in lib.table[bt]:
                    if tree is not t:continue
                    wt=bytes(z for z in range(225) if m&(1<<z))
                    diff=set(wt.translate(D4[REV[i]]))-set(p[1::2])
                    if diff!=({src} if src!=-1 else set()):continue
                    matches.append(dict(path=x['path'],kind=mode,sym=i,from_black=list(bt),from_white=list(wt),donor=src,
                      move=move(t),target=b,white=order,from_order=t[2] if t[0]=='g' else [],to_order=root.get('order',[]),
                      digest=r['digest'],nodes=r['nodes']))
            require(len(matches)>0 and all(row==matches[0] for row in matches),'ambiguous donor')
            out.append(matches[0])
    require(len(out)==32,'example count')
    atomic(U/'examples.json',dict(profile=ident8(),records=out))
    print('EXAMPLES',Counter(x['kind'] for x in out),flush=True)
if __name__=='__main__':examples()
