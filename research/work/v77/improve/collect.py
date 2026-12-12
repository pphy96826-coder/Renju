from improve import *
from checklocks import guard
def collect():
    grouped=Counter()
    winners={}
    for stem in ('checked','second','third','fourth'):
        p=BASE/(stem+'.json.gz')
        if not p.is_file():continue
        for h,t,s in read(p):
            if t and guard(bytes.fromhex(h),t):
                grouped[stem]+=1;winners[h]=(h,t,s['ticks'],stem)
    dump(BASE/'improvepatch.json.gz',sorted(winners.values()))
    print(grouped,len(winners))
if __name__=='__main__':collect()
