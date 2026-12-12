from standby74 import listen
from pathlib import Path
from types import SimpleNamespace as ns
from tempfile import TemporaryDirectory
import json, multiprocessing as mp
def check(how):
 with TemporaryDirectory() as folder:
    d=Path(folder);(d/'status.json').write_text('1')
    c,s=mp.Pipe()
    sender=ns(is_alive=lambda:True,pid=45)
    R=ns(pool={c:sender})
    t=bytes([1,2])
    E=ns(R=R,ext=set(),tail={c:(1,(t,1))},ahead={c:(1,(t,1))},grow=lambda:None)
    for _ in range(2):s.send(('ok',(t.hex(),{})))
    sleeps=[]
    def tick(delta):
        state=json.loads((d/'standby.json').read_text())
        assert state['workers']==[45] and state['draining']==1-len(sleeps)
        sleeps.append(delta)
        if len(sleeps)==2:(d/how).write_text('changed')
    result=listen(E,d,9,lambda:not (d/'STOP').exists(),lambda f,o:f.write_text(json.dumps(o)),tick)
    assert result==(how!='STOP') and sleeps==[1,10] and not E.tail and not E.ahead
    assert not (d/'standby.json').exists() and not (d/'WAKE').exists()
    c.close();s.close()
if __name__=='__main__':
 for trigger in ('WAKE','STOP','status.json'):check(trigger)
