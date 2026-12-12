from batch import *
def run_detail(n,budget,output):
    f=frontier()
    tasks=[]
    for j,b,w,r in read(ROOT/'neutral.json.gz'):
        p,m=f[j]
        if j!=37598 or 'token' not in r or b==p[-1]:continue
        tasks.append((j,p,b,w,r['token'],m,budget,8))
    result=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(switch,tasks):
            result.append(r)
            j,b,t,m,todo,s=r
            print(j,cells(b),f[j][1].bit_count(),s['first'],s['remaining'],s.get('ticks'),seq(bits(int(todo,16))),flush=True)
    write(ROOT/output,result)
if __name__=='__main__':run_detail(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
