"""Batch inference for tactical work ordering only. Read-only snapshot of pending after-Black positions."""
from proof44 import *
import subprocess,statistics
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import learn44 as NN,numpy as np
def choose():
    devices=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
    visible=os.environ.get('CUDA_VISIBLE_DEVICES')
    for l in devices.splitlines():
        idx,uuid,model,load,mem=[k.strip() for k in l.split(',')]
        if visible is not None and uuid not in visible.split(','):continue
        if 'A800' in model and int(load)==0 and int(mem)<20:
            os.environ['CUDA_VISIBLE_DEVICES']=uuid
            os.environ['CUDA_CACHE_DISABLE']='1'
            return model
def predict(rows):
    manifest=read(D/'cv.json');source=D/'white44.npz'
    require(sha(source.read_bytes()).hex()==manifest['weight_sha256'],'weights')
    with np.load(source,allow_pickle=False) as f:par=dict(f)
    start=time.monotonic();x,_=NN.batches(rows);init=time.monotonic()-start
    start=time.monotonic();scores=NN.model(x,par);cpu=time.monotonic()-start
    meta=dict(boards=len(rows),cells=len(rows)*225,features_ms=round(init*1000,2),cpu_ms=round(cpu*1000,2),model=manifest['weight_sha256'],device='cpu')
    gpu=choose() if '--gpu' in sys.argv else None
    if gpu:
        import torch
        if torch.cuda.is_available():
            torch.backends.cuda.matmul.allow_tf32=False
            def calc():
                tensor=lambda arr:torch.as_tensor(arr,device='cuda')
                z=(tensor(x)-tensor(par['mu']))/tensor(par['scale'])
                for i in range(3):
                    z=z@tensor(par['w'+str(i)])+tensor(par['b'+str(i)])
                    if i<2:z=torch.relu(z)
                return z[:,:,0].cpu().numpy()
            ts=[];err=0
            with torch.no_grad():
                for _ in range(6):
                    start=time.monotonic();pred=calc();ts.append(1000*(time.monotonic()-start))
                    err=max(err,float(abs(scores-pred).max()))
                    require(np.allclose(scores,pred,rtol=3e-5,atol=1e-4),'gpu mismatch')
            meta.update(device=gpu,warm_ms=round(statistics.median(ts[1:]),3),cold_ms=round(ts[0],3),max_error=err)
            scores=pred
    return scores,meta
def main():
    db=Graph()
    try:
        work=db.db.execute("""select b.pos,b.path,c.ord from backlog b join coverage c on b.profile=c.profile and b.pos=c.pos
          where b.profile=? and b.status='ready' and length(c.witness)=32 order by b.pos,c.witness""",(db.id,)).fetchall()
        candidates={}
        for k,p,order in work:
            if k not in candidates and len(candidates)<2500:candidates[k]=(p,order)
        require(candidates and ok(),'no tasks')
        rows=[(k,None,p,None,None) for k,(p,_) in candidates.items()]
        scores,meta=predict(rows);arr={}
        for score,(k,(a,order)) in zip(scores,candidates.items(),strict=True):
            top=[int(w) for w in np.argsort(-score,kind='stable') if int(w) not in a and int(w) not in order][:12]
            arr[k.hex()]=dict(order=list(order),first=top)
        atomic(D/'predictions.json',arr)
        meta.update(profile=db.id.hex(),predictions=sha((D/'predictions.json').read_bytes()).hex())
        atomic(D/'inference.json',meta);print(js(meta))
    finally:db.close()
if __name__=='__main__':main()
