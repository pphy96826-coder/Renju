"""Two real-board interruption examples. Use python3 -B study80/test_repair.py."""
import gzip,json
from pathlib import Path
from repair import replay,solve
from kill.api import verify,FORMAT,_digest

def pos(z):return bytes((15-int(a[1:]))*15+ord(a[0])-65 for a in z.split())
def classic(p,t):
    obj=dict(format=FORMAT,p=p.hex(),b=t[-1][0],d=t[-1][1],nodes=t)
    obj['sha256']=_digest(obj)
    return verify(p,obj,19)

def negative(p,t):
    for verifier in [classic,replay]:
        try:verifier(p,t)
        except ValueError:continue
        raise ValueError('accepted without both counter blocks')

def test_examples():
    for path,items in [('H8 F11 I7 E11 I8 D11 G11 H9','B11 C11'),('H8 F12 I7 E12 H7 D12 C12 H9','G12 H12')]:
        p=pos(path)
        data=json.loads(gzip.decompress(Path(__file__).with_name('repair-'+p.hex()+'.json.gz').read_bytes()))
        u,v=pos(items)
        assert (p.hex(),u,v)==(data['q'],data['u'],data['v'])
        donor=bytes.fromhex(data['ghost'])
        old=data['donor']
        classic(donor,old);replay(donor,old)
        negative(p,old)
        t,stats=solve(p,u,v,old)
        assert t==data['t']and stats==data['stats']and old[-1][1]==17 and t[-1][1]==19
        result=classic(p,t)
        assert all(result[k]==stats[k] for k in ['nodes','white','passes','implicit','forced','full'])
        row=t[-1];ex=dict(zip(row[4::2],row[5::2]))
        for w,b in [(u,v),(v,u)]:
            j=ex[w]
            assert t[j][0]==b
            bad=[r[:]for r in t];bad[j][0]=w
            negative(p,bad)
        print(path,items,result)
if __name__=='__main__':test_examples()
