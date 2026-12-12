from patterns9 import *
def batch():
    r=report('rh9new');jobs=[]
    for q in sorted(gaps(),key=lambda q:-int('M' in r[q.hex()][0][1])):
        for b,e,d,pv in r[q.hex()][:2]:
            jobs.append((q,b,29 if 'M'in e else 23,2450000 if 'M'in e else 680000,3,5))
    rows=[]
    with mp.get_context('fork').Pool(3)as pool:
        for v in pool.imap_unordered(task,jobs):
            rows.append(v)
            if v[1]:dump(BASE/'wins.json.gz',[a for a in rows if a[1]])
    dump(BASE/'locked.json.gz',rows)
if __name__=='__main__':batch()
