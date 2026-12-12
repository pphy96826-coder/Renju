from pv import *
def paths():
    acts=[]
    for h in ['J10 J8 J11','J10 J8 L8','G7 I7 I5','G7 I7 G8','J10 J8 K7']:
        q=start(h)
        r=report('rankbase78')[q.hex()]
        pv=r[0][3]
        for i in range(1,min(len(pv),10),2):
            a=q+bytes(pv[:i]);acts.append(a)
            if h in ('J10 J8 J11','J10 J8 K7','J10 J8 L8'):
                v=bytes(reflect(m)for m in a[3:]);acts.append(start('')+v)
    return list(dict.fromkeys(acts))
if __name__=='__main__':run(paths(),'diags')
