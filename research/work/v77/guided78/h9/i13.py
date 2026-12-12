from repair import *
from weave import weave
a=start('G7 J10 I8 I10 K11 J7 J9 K10 L10 K7 L6 K8')
q=a+pos('I13')
def save(t):
    print('found!',t[-1][:3],len(t))
    need(test(q,t),'test')
    print('verified',check(q.hex(),t))
    dump(BASE/'replyK.json.gz',[[q.hex(),t,0]])
def adopt():
    byq=load_data(['finalK','directK8-children']);opts={};best=[]
    for o,t in byq.items():
        if o[:-1]!=a:continue
        if test(q,t):save(t);return
        if t[-1][2]!=-3:continue
        b=t[-1][0]
        if b in opts:continue
        m=physical(q+bytes([b]))
        print('donor',cell(o[-1]),cell(b),len(t),t[-1][:3],m.bit_count()if m else '-')
        if m is None:continue
        opts[b]=1
        kids=t[-1];subdict=dict(zip(kids[4::2],kids[5::2]))
        missing=[];held={}
        for w in bits(m):
            z=q+bytes([b,w]);s=subgraph(t,subdict.get(w,kids[3]))
            if test(z,s):held[w]=s
            else:missing.append(w)
            if len(missing)>9:break
        print('remaining',cell(b),len(missing),seq(missing))
        if len(missing)<=9:best.append((len(missing),b,held,missing))
    for cost,b,held,missing in sorted(best):
        for w in missing:
            x=q+bytes([b,w]);v,c=query(x,17,400000,13)
            if not v:
                v,s=solve(x,d=17,cap=1200000,prep=2,mode=5)
            if not v:print('missing',cell(b),cell(w));break
            held[w]=v
        else:
            t=combine(q+bytes([b]),held)
            if t:save(t);return
if __name__=='__main__':
    print('policy',seq(rank(q,Model()(q),10)),'gate',seq(gate(q,8)))
    adopt()
