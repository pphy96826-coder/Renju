"""Read-only full decode/replay and mutation tests against the current width-four ranks."""
import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import transfer as TX
from coverage import BASE,require,scope,Referee,board,atomic,scoped_room,seq
def main():
    require(scoped_room(),'disk or STOP')
    idx=TX.load_index(V);r=Referee()
    fixed=V.proof_pins(True);ctx=scope();results={}
    try:
        for w in [97,96,82,81]:
            root=bytes([112,w]);h=root.hex()
            obj=json.loads((BASE/('seeds-'+h+'.json')).read_text())
            require(obj['scope']==ctx and obj['width']==4 and obj['root']==h,'bad scope')
            z=json.loads((V.RUN/(h+'-progress.json')).read_text())
            require(z['width']==4,'wrong width')
            table=obj['edges'];ranks=z['ranks']
            checks=0;minimum=36
            for k,row in table.items():
                p=bytes.fromhex(row['p'])
                require(V.valid(p) and board(p).hex()==k and p.startswith(root),'bad seed path')
                t=TX.decode(V,table,p,ranks)
                g=V.plan_json(p,t)
                require(V.verify_phase(r,g,p,4,ranks,fixed,max_ply=35)==row['n'],'wrong node count')
                if checks==0:
                    fake=dict(ranks);key=board(p+bytes([t[1]])).hex()
                    fake[key]=list(reversed(fake[key]))
                    try:TX.decode(V,table,p,fake)
                    except ValueError:pass
                    else:raise AssertionError('changed rank accepted')
                    g['nodes'][0]['white'].pop(str(t[2][0]))
                    try:V.verify_phase(r,g,p,4,ranks,fixed,max_ply=35)
                    except ValueError:pass
                    else:raise AssertionError('missing white accepted')
                checks+=1;minimum=min(minimum,len(p))
            require(checks>0 and checks==obj['stats']['solved'],'no usable proofs')
            results[h]=dict(verified=checks,earliest=minimum,stitched=obj['stats'].get('stitched',0))
            print(seq(root),results[h],flush=True)
    finally:r.close()
    atomic(BASE/'seeds-verified.json',results)
if __name__=='__main__':main()
