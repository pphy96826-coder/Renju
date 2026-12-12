"""A local check on every reported tactical leaf, including cuts above 19 plies."""
from target import *
from fastverify78.run import replay

def check(h,t):
    q=bytes.fromhex(h)
    need(len(q)+t[-1][1]<=35 and guard(q,t),'invalid length or lock')
    if t[-1][1]<=19:return replay(q,t)['nodes']
    doc=cut(dict(proofs=[[h,t,'F10']]))
    checked={};active={}
    for h,t,tag in doc['proofs']:
        q=bytes.fromhex(h)
        if t:checked[colored(q)]=replay(q,t)['nodes']
        else:active[colored(q[:-1])]=q
    for k,a in active.items():
        need(guard(a[:-1],a[-1]),'lock')
        b=a[-1];B=mask(a[::2]);W=mask(a[1::2])
        need(judge(B^(1<<b),W,b)[0]in (OK,FIVE),'illegal move')
        need(not completions(W,B,False),'White win')
        f=completions(B,W);m=ALL&~(B|W)if not f else f if f.bit_count()==1 else 0
        for w in bits(m):
            key=colored(a+bytes([w]))
            need(key in checked or key in active,'incomplete cut')
    return sum(checked.values())
def audit(name):
    data=read(D/(name+'.json.gz'))
    out=[];cost=0;failures=[]
    for h,t,c,*rest in data:
        if not t:continue
        try:cost+=check(h,t)
        except ValueError as e:failures.append([h,str(e)]);continue
        out.append([h,t,c])
    print('verified',len(out),'out of',len(data),'nodes',cost,'rejections',failures[:3])
    dump(D/(name+'-verified.json.gz'),out)
if __name__=='__main__':audit(sys.argv[1])
