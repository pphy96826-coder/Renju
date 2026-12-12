from compare73 import *
from short70 import encoded
prefix='H8 I3 F6 D8 H4 C5 F4 C7 G5 K1 I5 N13 E5 O9 I6 M11 D7 G9 H7 F8 I8 D6'
def seq(s):return bytes((15-int(a[1:]))*15+ord(a[0])-65 for a in s.split())
def test():
    init()
    import compare73
    e=compare73.engine
    print(EXE,digest(EXE),flush=True)
    out=[]
    for suffix in ['', ' E7 I4', ' E7 I7', ' E7 I9']:
        p=seq(prefix+suffix)
        for ms in [100,500,2000]:
            for unrestricted in [False,True]:
                old=V.in_area
                if unrestricted:V.in_area=lambda x,p:True
                try:z=native(e,p,ms)
                finally:V.in_area=old
                print(suffix,ms,unrestricted,z['final'],z['first'],flush=True)
                out.append(dict(pos=prefix+suffix,p=p.hex(),ms=ms,unrestricted=unrestricted,**z))
                (HERE.parent/'trap73.json').write_bytes(encoded(dict(engine=digest(EXE),version=short.VERSION,results=out)))
if __name__=='__main__':test()
