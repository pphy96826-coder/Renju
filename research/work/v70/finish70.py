"""Close H11 via exact transposition after Black J11. Keep v67 unchanged."""
from live70 import *

P10=bytes.fromhex('704080427e4341467f44')
A11=P10+bytes([69])
DEFENSES={125:(98,'704080427e4341467f7d'),129:(97,'704080427e4341467f816144')}

def transpose70(u,q,w):
    b,h=DEFENSES[w]
    row=json.loads(gzip.decompress((D68/'close2'/(h+'.json.gz')).read_bytes()))
    require(row['closed'] and row['path']==h and row['profile']==ident8(),'unverified origin')
    c,=row['proofs'];g=c['graph']
    require(bytes(g['path']).hex()==h and c['nodes']==len(g['nodes']) and
            validate8(g,required(V,g),repair8.profile,35).hex()==c['digest'],'donor digest')
    donor=V.from_json(g);p=bytes.fromhex(h)
    if w==125:
        require(donor[0]=='g' and donor[1]==98 and 68 in donor[2],'wrong F7 parent')
        donor=donor[3][68];p+=bytes([98,68])
    old=p+bytes([69]);a=q+bytes([b])
    require(donor[0]=='g' and donor[1]==69 and rt(old)==rt(a) and len(old)==len(a),'not a transposition')
    require(reachable8(q,u.r,u.pins) and list(donor[2])==u.rank8(q,b),'reordered move')
    # The current board before Black 13 is different. Keep only the donor's
    # replies and descendants after proving the colored boards are identical.
    t=('g',b,donor[2],donor[3])
    certified=u.issue(q,t)
    return t,dict(from_path=old.hex(),to_path=a.hex(),origin=c['digest'],replay=certified)

def finish70(f,src):
    safe70()
    with local70() as u:
        p=P10;a=A11;k=rt(a)
        require(reachable8(p,u.r,u.pins) and tactic.block(p)==69,'not a forced block')
        for i in range(2,len(p),2):
            require(p[i+1] in u.rank8(p[:i],p[i]),'unranked ancestor')
        rr=check_action(u.r,p,69)
        full=set(range(226))-set(a)
        require(rr and full-{225}<=set(rr)<=full,'white coverage')
        legal=sorted(v for v in full if v!=225 and V.in_area(v,a))
        old=list(f.rank.get(k,[])[:8])
        saved=u.db.execute('SELECT ord FROM extra WHERE h=? AND a=?',k).fetchone()
        if saved:
            require(list(saved[0])[:len(old)]==old,'rank collision')
            old=list(saved[0])
        direct=sorted(full-DEFENSES.keys())
        answers=V.ask_many(u.r,[(a+bytes([w]),{'lines':[[125],[129]]}) for w in direct])
        require(len(answers)==len(direct)==213,'missing VCF answer')
        lines={};kids={};complex_proofs={}
        for w,result in zip(direct,answers):
            line=result.get('vcf')
            q=a+bytes([w])
            require(line in ([125],[129]) and line[0] not in q and V.vcf_within(u.r,q,line,35),'VCF '+str(w))
            lines[str(w)]=line
            kids[w]=('v',tuple(line))
        for w in DEFENSES:
            kids[w],complex_proofs[str(w)]=transpose70(u,a+bytes([w]),w)
        require(set(kids)==full,'partition')
        # Freeze only after all alternatives, including outside the generation
        # area and the extra virtual pass, have witnesses.
        raw=[] if len(old)==8 else V.ranks(u.e,a,legal,list(old),8,180)
        require(len(old)==8 or raw[:len(old)]==old,'old prefix')
        prefix=old if len(old)==8 else list(raw[:8])
        require(len(set(prefix))==len(prefix) and set(prefix)<=set(legal),'illegal native prefix')
        ws=list(prefix)
        if len(old)<8:
            for w in DEFENSES:
                if w not in ws:ws.append(w)
            require(len(ws)<=8,'native prefix precludes both long defenses')
            ws.extend(sorted([w for w in legal if w not in ws],key=lambda w:V.rate(w,a),reverse=True)[:8-len(ws)])
            require(set(DEFENSES)<=set(ws),'omitted long defense')
        require(len(set(ws))==len(ws)==8 and ws[:len(old)]==old,'wrong order')
        if len(old)<8:
            safe70()
            u.db.execute('INSERT OR IGNORE INTO extra VALUES(?,?,?,?,?)',(*k,bytes(ws),a,'all-replies-v70'))
        require(u.rank8(p,69)==ws,'frozen rank differs')
        t=('g',69,tuple(ws),{w:kids[w] for w in ws})
        claim=u.issue(p,t)
        rec=dict(profile=ident8(),p=p.hex(),a=a.hex(),old=old,native=raw,order=ws,legal=legal,
                lines=lines,pass_id=225,complex=complex_proofs,claim=claim,
                scope='All 214 placements plus virtual pass at White 12. Both long replies use the original frozen eight from White 14.')
        prior=D70/'all12.json'
        if prior.exists():
            previous=read(prior)
            require(all(previous[k]==rec[k] for k in rec if k not in ('old','native')),'different all-reply witness')
        else:atomic(prior,rec)
        f.trees[rt(p)]=t
        for w in ws:f.trees[rt(a+bytes([w]))]=kids[w]
        print('WHITE12',old,raw,ws,len(lines),claim['digest'],flush=True)
    supplements(f)
    safe70()

def finish():
    f,src,prior,t,main,deep=recover()
    absorb(f,src,D70/'branch')
    sweep(f,src,main,'after-again')
    finish70(f,src)
    left=sweep(f,src,main,'final-missing')
    require(not any(left.values()),'remaining gaps')
    doc=verify70(f,src,D70/'full')
    require(doc['coverage']==64 and len(doc['parents'])==8 and not doc['pending'] and
            STEM[:-1].hex() in doc['claims'],'incomplete opening')
    print('COMPLETE70',doc['claims'][STEM[:-1].hex()],flush=True)
if __name__=='__main__':finish()
