from mend import *
def classify(n):
    _,leaves,holes=roots(n)
    for i in range(10,26,2):
        counts=Counter(q[:i]for q in holes if len(q)>=i)
        print(n,i,len(counts),[(seq(q[7:]),v)for q,v in counts.most_common(4)])
def top():
    items=[('activeG10','G10 J7 E12 F11 J9'),('activeK11','K11 J7 J9 K10 H10 K7 F5'),('activeK11','K11 J7 J9 K10 L10 K7 L6'),('activeK11','K11 J7 J9 K10 L10 K7 L6 L9 N8'),('activeK11','K11 J7 J9 K10 L10 K7 L6 L9 N8 M9 M7')]
    done=[]
    for n,z in items:
        q=start('G7 J10 I8 I10 '+z)
        for d,mode,cap,prep in [(19,1,920000,1),(23,5,950000,2),(23,9,2350000,3)]:
            t,res=solve(q,d=d,mode=mode,prep=prep,cap=cap,width=11)
            print(n,z,mode,bool(t),res['ticks'],outpoint(res['refute']),t[-1][:3]if t else None,flush=True)
            if t and test(q,t):
                done.append([q.hex(),t,0]);dump(BASE/'pinch.json.gz',done);break
if __name__=='__main__':
    classify('activeK11');top()
