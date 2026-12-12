from sieve import *
from model import Model
from hints import rank
def opts(z,n=8):
    q=p(z);v=gate(q,n)[:n]
    more=rank(q,Model()(q),k=n)
    return seq(dict.fromkeys([*v[:3],*more[:5],*v[3:]]))
if __name__=='__main__':
    name=sys.argv[1];rows=[(z,opts(z))for z in sys.argv[2:]]
    print(rows,flush=True)
    with mp.get_context('fork').Pool(3)as pool:sieve(pool,rows,name)
