from benchmark import *
from quiet78.g11 import raw as deep
BASE=HERE/'quiet78/g11'
doc=report('apply782')
def roots():
    return [q for q in dependencies(doc) if group(q)=='G11']
def groups():
    options=defaultdict(list)
    for h,ws in doc['gaps'].items():
        a=bytes.fromhex(h)
        if group(a)=='G11' and len(a)>=5 and cell(a[3]) in ('J9','I8'):options[colored(a[:-1])].append((a,ws))
    for v in options.values():v.sort(key=lambda a:len(a[1]))
    return options
OP=groups()
def find(q,maxgap=1):
    out={};visited=set()
    def walk(q):
        k=colored(q)
        if k in visited:return
        visited.add(k)
        out[k]=q
        for a,ws in OP.get(k,[]):
            if len(ws)>maxgap:continue
            for w in ws:walk(a+bytes([w]))
    walk(q)
    return out
if __name__=='__main__':
    for q in roots():
        print(seq(q),'single',len(find(q)), 'two',len(find(q,2)), 'three',len(find(q,3)))
        for a in find(q).values():
            opts=OP.get(colored(a),[])
            if opts and len(opts[0][1])==1:continue
            print(seq(a),[(cell(b[-1]),len(ws),seq(ws[:3]))for b,ws in opts[:3]])
