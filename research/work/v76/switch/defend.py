from helper import *
def search_one(task):
    b,w,q,n=task
    return [b,w,search(q,19,n)]
def run(n,budget,output):
    f=frontier();tasks=[]
    for j,b,t,m,h,s in read(ROOT/'detail.json.gz'):
        if s['remaining']>2:continue
        for w in bits(int(h,16)):
            p=f[j][0][:-1]+bytes([b,w])
            tasks.append((b,w,p,budget))
    with mp.get_context('fork').Pool(n)as pool:
        out=[]
        for b,w,r in pool.imap_unordered(search_one,tasks):
            out.append([b,w,r])
            print(cells(b),cells(w),r.get('d',0),r['stats']['ticks'],flush=True)
    write(ROOT/output,out)
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
