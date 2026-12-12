"""Train an auxiliary ranking model for EXTRA White replies where the tactical library has a gap.
No model output enters a verifier, alters a frozen order or discards a move.
"""
import sys,os,time,json,collections,hashlib,sqlite3
from pathlib import Path
import numpy as np
def readboards(path,live=False,omit=None):
    uri=Path(path).resolve().as_uri()+'?mode=ro'+('' if live else '&immutable=1')
    con=sqlite3.connect(uri,uri=True,timeout=15)
    try:
        ids=[k for k,r in con.execute('select id,spec from profile') if json.loads(r)['width']==4 and json.loads(r)['cap']==35]
        assert len(ids)==1
        rows=con.execute("""select p.id,p.orbit,p.sample,z.hits,z.missing from zone z join position p on p.id=z.pos
                      where z.profile=? order by z.pos""",(ids[0],)).fetchall()
        skip=omit or set()
        return [(k,o,p,b,w) for k,o,p,b,w in rows if o not in skip],ids[0]
    finally:con.close()
def mixed(rows):return [r for r in rows if any(r[3]) and any(r[4])]
def tobool(rows,col):
    return np.unpackbits(np.frombuffer(b''.join(z[col] for z in rows),np.uint8).reshape(-1,32),axis=1,bitorder='little')[:,:225].astype(bool)
def geometry():
    xy=np.array([(i%15,i//15) for i in range(225)])
    delta=np.abs(xy[:,None]-xy[None,:]);d=delta.max(2);line=(delta.min(2)==0)|(delta[:,:,0]==delta[:,:,1])
    base=(5*np.maximum(0,3-d)+4*np.maximum(0,5-d)*line).astype('f')
    kern=np.stack([(d==1),(d==2),line&(d<=2),line&(d==3),line&(d==4),base/12],2).astype('f')
    windows=[]
    for u,v in xy:
        for a,b in [(1,0),(0,1),(1,1),(1,-1)]:
            if 0<=u+4*a<15 and 0<=v+4*b<15:
                windows.append([15*(v+i*b)+u+i*a for i in range(5)])
    windows=np.asarray(windows)
    to=np.zeros((len(windows),225),'f')
    to[np.arange(len(to))[:,None],windows]=1
    return base,kern.reshape(225,-1),to
BASE,K,WIN=geometry()
def features(rows):
    n=len(rows);colors=np.zeros((n,2,225),'f')
    for i,(_,_,p,_,_) in enumerate(rows):
        colors[i,0,list(p[::2])]=1;colors[i,1,list(p[1::2])]=1
    around=(colors.reshape(-1,225)@K).reshape(n,2,225,-1)
    rate=colors.sum(1)@BASE
    x=[around[:,j] for j in [0,1]]
    B,W=[np.rint(colors[:,j]@WIN.T) for j in [0,1]]
    hist=[]
    for a,b in [(B,W),(W,B)]:
        for u in range(1,5):
            cnt=((a==u)&(b==0)).astype('f')@WIN
            hist.extend([cnt,np.broadcast_to(cnt.max(1,keepdims=True),cnt.shape)])
        hist.append(((a>=2)&(b>0)).astype('f')@WIN)
    hist.append(np.broadcast_to(colors.sum((1,2))[:,None]/35,(n,225)))
    return np.concatenate(x+[np.stack(hist,2)],2),rate
def batches(rows):
    x=[];b=[]
    for i in range(0,len(rows),128):
        a,r=features(rows[i:i+128]);x.append(a);b.append(r)
    return np.concatenate(x),np.concatenate(b)
def model(x,par):
    y=(x-par['mu'])/par['scale']
    for i in range(3):
        y=y@par['w'+str(i)]+par['b'+str(i)]
        if i<2:y=np.maximum(y,0)
    return y[:,:,0]
def metrics(scores,valid,miss):
    order=np.argsort(-np.where(valid,scores,-np.inf),axis=1,kind='stable')
    best=np.take_along_axis(miss,order,axis=1).argmax(1)+1
    return dict(boards=len(best),found1=int((best<=1).sum()),found4=int((best<=4).sum()),
          found8=int((best<=8).sum()),mean_first=round(float(best.mean()),3),median_first=float(np.median(best)))
def train(x,y,mask):
    import torch
    torch.manual_seed(8126);torch.set_num_threads(2)
    mu=x[mask].mean(0);scale=np.maximum(.2,x[mask].std(0))
    xx=torch.from_numpy((x-mu)/scale);yy=torch.from_numpy(y.astype('f')/y.sum(1,keepdims=True).astype('f'))
    allowed=torch.from_numpy(mask)
    nn=torch.nn
    net=nn.Sequential(nn.Linear(x.shape[2],48),nn.ReLU(),nn.Linear(48,24),nn.ReLU(),nn.Linear(24,1))
    opt=torch.optim.AdamW(net.parameters(),lr=.003)
    for _ in range(22):
        for ix in torch.randperm(len(y)).split(32):
            score=net(xx[ix])[:,:,0].masked_fill(~allowed[ix],-1e8)
            loss=-(yy[ix]*torch.log_softmax(score,dim=1)).sum(1).mean()
            opt.zero_grad();loss.backward();opt.step()
    par=dict(mu=mu,scale=scale)
    for i,layer in enumerate([net[0],net[2],net[4]]):
        par['w'+str(i)]=layer.weight.detach().numpy().T.copy()
        par['b'+str(i)]=layer.bias.detach().numpy().copy()
    pred=model(x,par)
    with torch.no_grad():
        assert np.allclose(pred,net(xx)[:,:,0].numpy(),rtol=1e-4,atol=2e-4)
    return par
def run():
    d=Path(__file__).resolve().parent.parent
    path=Path(sys.argv[2]);raw,profile=readboards(path)
    if sys.argv[1]=='train':
        rows=mixed(raw)
        x,baseline=batches(rows);y=tobool(rows,4);valid=tobool(rows,3)|y
        cv=np.zeros_like(baseline)
        # Group every D4 orbit into one fold, never split replies for one board.
        fold=np.array([hashlib.sha256(o).digest()[0]%4 for k,o,p,h,m in rows])
        for j in range(4):
            idx=fold!=j;params=train(x[idx],y[idx],valid[idx])
            cv[~idx]=model(x[~idx],params)
        p=train(x,y,valid)
        np.savez_compressed(d/'white44.npz',**p)
        out=dict(orbit_folds=4,profile=profile.hex(),sample=len(raw),weight_sha256=hashlib.sha256((d/'white44.npz').read_bytes()).hexdigest(),baseline=metrics(baseline,valid,y),mlp=metrics(cv,valid,y))
        (d/'cv.json').write_text(json.dumps(out))
    else:
        assert sys.argv[1]=='test'
        rows2,profile2=readboards(Path(sys.argv[3]),True,{z[1] for z in raw})
        assert profile==profile2
        rows=mixed(rows2);x,b=batches(rows)
        mask=tobool(rows,3);y=tobool(rows,4);valid=mask|y
        cv=json.loads((d/'cv.json').read_text());w=d/'white44.npz'
        assert hashlib.sha256(w.read_bytes()).hexdigest()==cv['weight_sha256']
        with np.load(w,allow_pickle=False) as ar:par=dict(ar)
        t=time.monotonic();pred=model(x,par);elapsed=time.monotonic()-t
        out=dict(profile=profile.hex(),fresh=len(rows2),baseline=metrics(b,valid,y),mlp=metrics(pred,valid,y),seconds=elapsed,
                 snapshot=[dict(id=k.hex(),path=p.hex(),hit=h.hex(),miss=m.hex()) for k,o,p,h,m in rows])
        (d/'holdout.json').write_text(json.dumps(out,separators=(',',':')))
        out.pop('snapshot')
    print(json.dumps(out))
if __name__=='__main__':run()
