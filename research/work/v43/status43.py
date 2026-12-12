"""Read-only round-5 status with a check against the pre-launch backup."""
from jobs import *
def main():
    lines=(Y/'round5.log').read_text().splitlines()
    logs=[]
    for line in lines:
        if line.startswith('{') and line.endswith('}'):
            try:logs.append(json.loads(line))
            except ValueError:pass
    D,=Y.glob('before-5-*')
    hashes=read(D/'hashes.json')
    require(all(sha((D/k).read_bytes()).hex()==v for k,v in hashes.items()),'backup')
    m=read(V.RUN/'manifest.json')
    z=dict(utc=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),active=m['active'],width=m['width'],cap=m['max_ply'],
           gate2=m['phases']['2']['complete'],backup_files=len(hashes),roots={},errors=sum('Traceback' in t or 'Error:' in t for t in lines))
    for h in ROOTS:
        root=seq(bytes.fromhex(h))
        before=read(D/'width-v21'/(h+'-progress.json'))
        cur=read(V.RUN/(h+'-progress.json'))
        trace=read(V.W/('w4-width21-'+h+'.json'))
        rec=[l for l in logs if l.get('root')==root]
        stat=[l for l in rec if l.get('event') in ('graph43-runtime','graph43-end')]
        z['roots'][root]=dict(retained=all(cur['ranks'].get(k,[])[:len(v)]==v for k,v in before['ranks'].items()),
           previous_ranks=len(before['ranks']),ranks=len(cur['ranks']),old_visits=before['visits'],visits=cur['visits'],
           last_open=cur['hole'],dfpn=[l for l in rec if l.get('event')=='graph43-dfpn'],
           stats=stat[-1]['stats'] if stat else {},current=seq(bytes(trace['current'])),phase=trace['phase'],
           closed=bool(m['phases'].get('4',{}).get('results',{}).get(h,{}).get('receipt')))
    atomic(Y/'run5.json',z)
    print(z['utc'],z['active'],z['backup_files'],z['errors'])
    for root,s in z['roots'].items():
        print(root,s['retained'],s['ranks']-s['previous_ranks'],s['visits']-s['old_visits'],s['closed'],len(s['dfpn']),sum(int(t['verified']) for t in s['dfpn']),s['stats'],s['current'])
if __name__=='__main__':main()
