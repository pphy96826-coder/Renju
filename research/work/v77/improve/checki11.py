from improve import *
from checklocks import guard
def replay(row):
    h,t,c=row;q=bytes.fromhex(h)
    if not t or not guard(q,t):return None
    verify(q,token(q,t),19,pt('I11'))
    return row
if __name__=='__main__':
    rs=read(BASE/'i11.json.gz')
    done=[]
    with mp.get_context('fork').Pool(3)as pool:
        for a in pool.imap_unordered(replay,rs):
            if a:
                done.append(a)
                if len(done)%10==0:print('verified',len(done),flush=True)
    dump(BASE/'patchi11.json.gz',done)
    print('final',len(done))
