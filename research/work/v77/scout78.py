from distribute import *
def inspect(s):
    d=report(s)
    rk={}
    for path in sorted(OUT.glob('rank*.json.gz')):
        r=read(path)
        if type(r)is dict:rk.update(r)
    def val(q):
        z=rk.get(q.hex(),[])
        return ' '.join(cell(b)+'('+v+')'for b,v,*_ in z[:2])
    for q,x in dependencies(d).items():
        print(seq(q),len(x))
        for line in list(rows_for(d,q).values())[:9]:
            print(' ',seq(line[4:]),val(line))
if __name__=='__main__':inspect(sys.argv[1])
