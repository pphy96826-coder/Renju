from pv import *
if __name__=='__main__':
    ranked=report('rh9new');cases=[]
    for q in gaps():
        if q==start('G7 I8 G9'):continue
        vals=ranked[q.hex()]
        for b,e,d,v in vals[:2]:
            if len(v)<1:continue
            for i in range(1,min(len(v)+1,6),2):
                a=q+bytes(v[:i]);m=reply_mask(a)
                if m is not None and (m.bit_count()<2 or any((mask(a[::2])&seg).bit_count()==3 and not (mask(a[1::2])&seg)for seg,ends in FIVE_AT[a[-1]])):cases.append(a)
    run(list(dict.fromkeys(cases)),'other')
