"""Try a stronger fork as a replacement move, then check every real reply afresh."""
from diagnostics import *
def shrink(t,bad):
    new=[];remap={}
    def visit(i):
        if i in remap:return remap[i]
        b,d,f,*r=t[i]
        if i==bad:row=[b,3,-1]
        elif f>=0:
            child=visit(r[0]);row=[b,new[child][1]+2,f,child]
        elif f==-3:
            sub=[visit(v)for v in r[::2]]
            row=[b,2+max(new[v][1]for v in sub),f,sub[0]]
            for w,v in zip(r[1::2],sub[1:]):row.extend([w,v])
        else:row=t[i]
        remap[i]=len(new);new.append(row)
        return remap[i]
    visit(len(t)-1)
    return new
def fix(z):
    w,x,y,why,found=z
    q=bytes([112,w,128,x,127,y])
    t=tab[x,127,y]
    t0=time.process_time_ns()
    for step in range(6):
        a=array('i')
        for r in t:a.append(len(r));a.extend(r)
        counters=(C.c_uint64*6)()
        reason=-c.replay75(q,len(q),19,-1,(C.c_int*len(a)).from_buffer(a),len(a),counters)
        if reason!=6:break
        t=shrink(t,counters[0])
        try:play(q,t)
        except ValueError:continue
        return [w,x,y,True,step+1,(time.process_time_ns()-t0)//1000]
    return [w,x,y,False,step+1,(time.process_time_ns()-t0)//1000]
if __name__=='__main__':
    c=compile_probe()
    tab={tuple(t[:3]):t[3] for t in json.loads(gzip.decompress(MATRIX.read_bytes()))}
    def idx(v):return 15*(15-int(v[1:]))+ord(v[0])-65
    tests=[[idx(w),idx(x),idx(y),k,f]for w,x,y,k,f in json.loads((HERE/'diagnostics.json').read_bytes())['rejections'] if k=='more_winning_points']
    with mp.get_context('fork').Pool(5)as pool:data=pool.map(fix,tests,chunksize=4)
    print(Counter((int(coord(w)[1:])>=12,s)for w,x,y,s,*_ in data))
    (HERE/'patch.json').write_text(json.dumps(data)+'\n')
