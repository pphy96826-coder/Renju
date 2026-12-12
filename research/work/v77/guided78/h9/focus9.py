from pv import *
def lines():
    out=[]
    q=start('G7 I8 I7')
    for n in ('rh9deep','rh9new'):
        vals=report(n)[q.hex()][0][3]
        for i in range(1,len(vals),2):
            a=q+bytes(vals[:i]);out.append(a)
    for z in ['G7 I8 I7 J8 K8 H10 K7','G7 I8 I7 J8 G8']:
        q=start(z);out.extend(q+bytes([b])for b in gate(q,3)[:3])
    return list(dict.fromkeys(out))
if __name__=='__main__':run(lines(),'focus')
