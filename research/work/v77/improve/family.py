from improve import *
from checklocks import guard
def merge():
    by={}
    for f in [BASE/'patchj7.json.gz',BASE/'patchi11.json.gz',BASE/'patchg9.json.gz']:
        if not f.is_file():continue
        for h,t,c in read(f):
            q=bytes.fromhex(h)
            need(bool(t)and guard(q,t),'policy')
            by[h]=[h,t,c]
    dump(OUT/'familypatch.json.gz',list(by.values()))
    print('families',len(by),flush=True)
if __name__=='__main__':merge()
