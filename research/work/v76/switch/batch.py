from options import *
from reference import completions

def line(board,b):
    A=board+bytes([b]);B=mask(A[::2]);W=mask(A[1::2])
    wins=completions(B,W)
    return set(bits(wins))
def switch(task):
    j,p,b,w,t,m,budget,num=task
    q=p[:-1]+bytes([b])
    todo=ALL&~mask(q)
    stats=Counter()
    tokens=[]
    answers=[]
    def project(t):
        nonlocal todo
        marks=[]
        for z in bits(todo):
            try:
                new=bind(q+bytes([z]),t)
                d=verify(q+bytes([z]),new,19)['d']
            except ValueError:continue
            marks.append(z);todo^=1<<z
        tokens.append(t);answers.append(marks)
    project(t)
    stats.update(first=todo.bit_count())
    if budget:
        for _ in range(num):
            if not todo:break
            moves=sorted(bits(todo),key=lambda x:(0 if (1<<x)&m else 1,abs(x%15-7)+abs(x//15-7),x))
            choices=[x for x in moves if x not in attempts] if _ else moves
            if not choices:break
            if not _:attempts=set()
            z=choices[0];attempts.add(z)
            r=search(q+bytes([z]),15,budget)
            stats.update(ticks=r['stats']['ticks'],searches=1)
            if r.get('token'):project(r['token'])
    stats.update(remaining=todo.bit_count())
    return [j,b,tokens,answers,format(todo,'x'),dict(stats)]

def run(n,budget,num,output):
    f=frontier()
    tasks=[]
    for j,b,w,r in read(ROOT/'neutral.json.gz'):
        p,m=f[j]
        if 'token' not in r or b==p[-1] or j in (34214,39495,39496):continue
        if r['d']==1 and m.bit_count()<=2:continue
        tasks.append((j,p,b,w,r['token'],m,budget,num))
    result=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(switch,tasks):
            result.append(r)
            j,b,t,m,todo,s=r
            print(j,cells(b),f[j][1].bit_count(),s['first'],s['remaining'],s.get('ticks'),flush=True)
    write(ROOT/output,result)
if __name__=='__main__':run(*map(int,sys.argv[1:4]),sys.argv[4])
