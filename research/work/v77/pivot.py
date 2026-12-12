from cascade import *
from explore import probes,scorejob,screen
def offer(doc):
    book={'H11':'H7 I7 F6 G8 I8','H10':'G8 H6 I9 H9 J8 F8 G9','G11':'I8 G9 J10 I7 H7','F10':'I8 I9 H7 I7 J9','G10':'G7 I8 J7 G8 I9 H9','G9':'I9 H6 F6 I8 H9 F7 G8','H9':'G7 J10 G8 I10 J8 H7 J9'}
    known=defaultdict(set)
    for h in doc['gaps']:
        a=bytes.fromhex(h);known[colored(a[:-1])].add(a[-1])
    for q,sub in sorted(dependencies(doc).items(),key=lambda item:-len(item[1])):
        if must(q)>=0:continue
        n=0
        for b in dict.fromkeys([*pos(book[group(q)]),*gate(q,6)]):
            if b in q or b in known[colored(q)]:continue
            a=q+bytes([b])
            if reply_mask(a)is not None:
                yield a;n+=1
                if n>=(5 if len(sub)>10 else 2 if len(sub)>1 else 1):break
def improve_parent(doc):
    for h,ws in sorted(doc['gaps'].items(),key=lambda it:-len(it[1])):
        a=bytes.fromhex(h);q=a[:-1]
        if len(a)>5 and len(ws)>10 and must(q)<0:
            for b in gate(q,5):
                if b!=a[-1] and reply_mask(q+bytes([b]))is not None:yield q+bytes([b])
if __name__=='__main__':
    doc=report(sys.argv[1]);n=int(sys.argv[2]);name=sys.argv[3]
    moves=list(offer(doc))+list(improve_parent(doc))
    wave(moves,n,name)
