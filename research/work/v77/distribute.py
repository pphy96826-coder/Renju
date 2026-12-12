from cascade import *
from agenda import Agenda
import csv,zipfile
PUB=HERE.parents[1]/'outputs'
PAIRS=[('clean77','verified77'),('add77','extra77')]
if (OUT/'last77.json').exists():PAIRS.append(('end77','last77'))
if (OUT/'done77.json').exists():PAIRS.append(('focus77','done77'))
if (OUT/'root77.json').exists():PAIRS.append(('h1177','root77'))
if (OUT/'gdone77.json').exists():PAIRS.append(('g1177','gdone77'))
def snapshot():return report('s22' if len(PAIRS)>5 else 's21' if len(PAIRS)>4 else 's20' if len(PAIRS)>3 else 's19'if len(PAIRS)>2 else 's18')
def gather():
    good={};cnt=0
    for cert,check in PAIRS:
        data=read(OUT/(check+'.json'))
        need(not data['unused']and data['sha256']==hashlib.sha256((OUT/(cert+'.json.gz')).read_bytes()).hexdigest(),'verification')
        need(not set(good)&data['depths'].keys(),'overlap')
        good.update(data['depths']);cnt+=data['decisions']
    return good,cnt
def rows_for(doc,q):
    def unfold(q,line):
        if q.hex()in doc['frontier']:
            need(colored(line)==colored(q),'alias')
            return {canon(q)[0]:line}
        h=doc['plan'][colored(q).hex()]
        a=bytes.fromhex(h);out={}
        for w in doc['gaps'][h]:
            out.update(unfold(a+bytes([w]),line+bytes([a[-1],w])))
        return out
    return unfold(q,q)
def writecsv(name,headers,rows):
    with (PUB/(name+'-v77.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        r=csv.writer(f);r.writerow(headers);r.writerows(rows)
def export():
    doc=snapshot()
    dep=dependencies(doc)
    keylines={q:rows_for(doc,q)for q in dep}
    freq=Counter(k for ks in dep.values()for k in ks)
    need(all(set(keylines[q])==ks for q,ks in dep.items()),'dependency')
    confirmed,count=gather()
    roots=sorted(ROOTS.values(),key=lambda p:(len(doc['left'].get(p.hex(),[])),p))
    todo=[];allrows=[];out=[];scores=Counter()
    for q,keys in dep.items():
        for k in keys:scores[k]+=1/len(keys)**2
    for p in roots:
        name=group(p);rec=dict(name=name,p=list(p),b=cell(p[2]),pending=[],closed={})
        for w in bits(ALL&~mask(p)):
            q=p+bytes([w]);shown=('H8',name,cell(p[2]),cell(w))
            need((q in dep) != (q.hex()in confirmed),'claim mismatch')
            if q in dep:
                v=keylines[q];b=next(iter(v.values()))[4]
                rows=sorted(v.items(),key=lambda item:(-scores[item[0]],item[1]))
                tips=[seq(a)for k,a in rows];khi=rows[0][0]
                rec['pending'].append(dict(i=w,b=cell(b),tips=tips))
                for k,a in rows:
                    todo.append((round(scores[k],8),len(v),name,cell(w),cell(b),freq[k],len(a),seq(a),k.hex()))
                allrows.append([*shown,'待补','',len(v),cell(b),tips[0]])
            else:
                d=confirmed[q.hex()];rec['closed'][w]=d
                allrows.append([*shown,'已复验',d,0,'',''])
        out.append(rec)
    need(len(allrows)==1554 and len(confirmed)+len(dep)==1554,'scope')
    family=defaultdict(lambda:defaultdict(set))
    for q,bykey in keylines.items():
        for k,path in bykey.items():family[(group(q),cell(path[4]),cell(path[5]))][q[-1]].add(k)
    cohorts=[]
    for (g,b,w),members in family.items():
        if len(members)<2:continue
        cohorts.append((g,b,w,len(members),len(set().union(*members.values())),seq(sorted(members))))
    writecsv('Groups',['白二','黑五','白六','涉及白四路线数','该组合下不同末端数','白四选点'],sorted(cohorts,key=lambda r:(-r[3],-r[4],r)))
    writecsv('Lines',['黑一','白二','黑三','白四','进度','最晚获胜手数','待补末端数','候选黑五','首个待补盘面'],allrows)
    todo.sort(key=lambda r:(-r[0],r[1],r[2],r[3],r[7]))
    writecsv('Queue',['初始优先分','本路线待补数','白二','白四','候选黑五','被几条路线引用','已落手数','到达盘面的棋序','对称规范键'],todo)
    (PUB/'Map-v77.html').write_text((HERE/'map77.html').read_text().replace('PAYLOAD',json.dumps(out,separators=(',',':'))))
    print('total',len(confirmed),count,'gaps',len(dep),'leaves',len(freq),len(todo),'share',Counter(freq.values()),'depth',Counter(len(k)-1 for k in freq))
    print('hist',Counter(min(len(v),5)for v in dep.values()),'center',Counter(max(abs(q[3]%15-7),abs(q[3]//15-7))for q in dep))
    for p in roots:
        vals={q:k for q,k in dep.items()if q[:3]==p}
        print(group(p),cell(p[2]),len(vals),len(set().union(*vals.values())),seq(q[-1] for q,v in vals.items()if len(v)==1),[(cell(q[-1]),len(v))for q,v in sorted(vals.items(),key=lambda it:-len(it[1]))[:2]])
if __name__=='__main__':export()
