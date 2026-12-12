"""A bounded batch of five-window features. Never a judge or a source of legal moves."""
from graph43 import *
import subprocess,array
def main():
    require(room(),'stop')
    positions={}
    for h in ROOTS:
        z=read(V.RUN/(h+'-progress.json'))
        for p in sorted((bytes.fromhex(k) for k in z['paths'] if len(k)<=60),key=len)[:2048]:
            positions[board(p)]=p
    with tempfile.TemporaryDirectory(dir=Y) as d:
        d=Path(d);a=d/'input';b=d/'output';buf=bytearray()
        for p in positions.values():
            row=bytearray(225)
            for i,m in enumerate(p):row[m]=1+i%2
            buf.extend(row)
        a.write_bytes(buf)
        env=dict(os.environ,CUDA_CACHE_DISABLE='1');device=None
        if '--gpu' in sys.argv:
            stats=subprocess.check_output(['nvidia-smi','--query-gpu=uuid,name,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
            allowed=os.environ.get('CUDA_VISIBLE_DEVICES')
            for line in stats.splitlines():
                uuid,name,usage,mb=[u.strip() for u in line.split(',')]
                if allowed is not None and uuid not in allowed.split(','):continue
                if int(usage)==0 and int(mb)<20 and 'A800' in name:
                    env['CUDA_VISIBLE_DEVICES']=uuid
                    device=name;break
        z=json.loads(subprocess.check_output([str(Y/'screen'),str(a),str(b),str(int(device is not None))],env=env,text=True,timeout=30))
        values=array.array('i');values.frombytes(b.read_bytes());require(len(values)==225*len(positions),'size')
        picks={}
        for i,(k,p) in enumerate(positions.items()):
            scores=values[225*i:225*(i+1)]
            top=sorted((m for m in range(225) if scores[m]>0 and V.in_area(m,p)),key=lambda m:-scores[m])[:4]
            picks[k.hex()]=top
        z.update(boards=len(picks),device=device,verified_equal=bool(device),ranking_only=True)
        atomic(Y/'picks.json',picks);atomic(Y/'screen.json',z);print(z)
if __name__=='__main__':main()
