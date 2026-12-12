from compact import *
def rotated(t,cells):
    v=[];memo={}
    def walk(i):
        if i in memo:return memo[i]
        r=t[i];b,d,f=r[:3];b=reflect(b)
        if b<0:raise ValueError('offboard')
        row=[b,d,f]
        if f>=0:
            row[2]=reflect(f)
            if row[2]<0:raise ValueError('offboard')
            row.append(walk(r[3]))
        if f==-3:
            row.append(walk(r[3]))
            for w,j in sorted((reflect(w),j)for w,j in zip(r[4::2],r[5::2])if reflect(w)>=0 and reflect(w)not in cells):
                row.extend((w,walk(j)))
            row[1]=max(v[j][1]for j in row[3::2])+2
        memo[i]=len(v);v.append(row);return memo[i]
    walk(len(t)-1)
    return v
def rebound(a,byq):
    missing=[];m=reply_mask(a)
    s=start('')+bytes(reflect(w)for w in a[3:])
    for w in bits(m):
        q=a+bytes([w])
        if q in byq:continue
        t=byq.get(s+bytes([reflect(w)]))if reflect(w)>=0 else None
        if t:
            try:v=rotated(t,q)
            except ValueError:pass
            else:
                if test(q,v):byq[q]=v;continue
        missing.append(q)
    return missing
def xfer():
    data=load_data(['diags'])
    a=start('G7 I7 I5 J8')
    closed(data,"G7 I7 I5 J8 H6 F8")
    todo=rebound(a,data)
    print('residual',list(map(seq,todo)))
    if not todo:
        closed(data,'G7 I7 I5 J8')
        q=a[:-1]
        if q in data:
            t=data[q];print('checked',check(q.hex(),t));dump(BASE/'i5.json.gz',[[q.hex(),t,0]])
if __name__=='__main__':xfer()
