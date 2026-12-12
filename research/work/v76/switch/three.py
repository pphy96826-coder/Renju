from project import *
from base76 import cell
def three():
    f=[]
    for j,d in ((39477,'D11'),(39476,'C11'),(39452,'H14')):
        w=cell(d);q=E[j][0]+bytes([w])
        for b in list(options(q))[::-1]:f.append((j,w,b))
    return f
def run(t):
    with mp.get_context('fork').Pool(t)as pool:
        out=[]
        for item in pool.imap_unordered(test,[(*job,60000,2)for job in three()]):
            j,w,b,t,h,s=item;out.append(item)
            print(j,cells(w),cells(b),s,seq(list(bits(int(h,16)))[:8]),flush=True)
    write(ROOT/'three.json.gz',out)
if __name__=='__main__':run(int(sys.argv[1]))
