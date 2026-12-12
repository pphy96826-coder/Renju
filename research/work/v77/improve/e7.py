from improve.alternative import *
Q=P+bytes([pt('I8')])
def checkjob(pair):
 b,w=pair
 q=Q+bytes([b,w])
 t,c=query(q,19,90000,10)
 if not t:
    t,z=raw(q,19,480000,40)
    c+=z['ticks']
 if t:
    verify(q,token(q,t),19)
    need(guard(q,t),'lock')
 return [q.hex(),t,c]
def jobs():
 for bs in ('E7','H7','D7','I7','I8'):
    b=pt(bs);m=reply_mask(Q+bytes([b]))
    if m is None:continue
    for w in bits(m):yield b,w
if __name__=='__main__':
 out=[]
 with mp.get_context('fork').Pool(3)as pool:
    for h,t,c in pool.imap_unordered(checkjob,jobs(),chunksize=5):
        q=bytes.fromhex(h);out.append([h,t,c])
        if c>6:print(cell(q[-2]),cell(q[-1]),bool(t),c,flush=True)
 print('done',len(out),Counter((cell(bytes.fromhex(h)[-2]),bool(t))for h,t,c in out))
 dump(BASE/'e7.json.gz',out)
