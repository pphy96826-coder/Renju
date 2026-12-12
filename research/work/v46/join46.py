"""Verify the original fixed continuation bottom up. Missing children keep a node open."""
from spine46 import *
def combine(row,carry=None):
    a=bytes.fromhex(row['path']);p=a[:-1]
    if row.get('terminal'):return dict(black=a[-1],terminal='B five'),[]
    required=set(row['points']);sub={};bad=[]
    for m in sorted(required):
        q=a+bytes([m]);t=carry if carry and m==row['next'] else read_piece(q)
        if t:sub[str(m)]=t
        else:bad.append(m)
    if bad:return None,bad
    return dict(black=a[-1],groups=row['groups'],subs=sub),[]
def join():
    r=Referee();lines=read(OUT/'spine.json')['sites'];carry=None
    try:
        require(P7+moves(authored)==bytes.fromhex(lines[-1]['path']),'main')
        root(r)
        for z in reversed(lines):
            a=bytes.fromhex(z['path']);p=a[:-1]
            require(V.proof_pins(True)[board(p)][0]==a[-1] and V.in_area(a[-1],p),'fixed black')
            if piece_path(p).exists():
                carry=read_piece(p)
                print('CACHED',seq(p),read(piece_path(p))['nodes'],flush=True);continue
            if z['black']==11:
                for w in z['points']:
                    q=a+bytes([w])
                    if w==z['next'] or piece_path(q).exists():continue
                    old=seed(127).get(board(q))
                    if old:keep_piece(q,old,'recheck lifted I8')
            t,bad=combine(z,carry)
            if not t:
                print('OPEN',seq(a),len(bad),seq(bytes(bad[:16])),flush=True)
                return
            doc=compile_doc(p,t)
            require(cl.verify(doc,False)==len(doc['nodes']),'node')
            carry=t
            if z['black'] in [21,19,17,15,13,11,9]:
                if z['black']==9:
                    num=store(p[-1],t,'fixed spine')
                else:num=keep_piece(p,t,'fixed spine')
                print('SEALED',seq(p),num,flush=True)
    finally:r.close()
if __name__=='__main__':
    with (OUT/'join.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        join()
