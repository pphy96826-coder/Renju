"""Retry only obligations still missing after a completed transfer trial, with deeper guidance."""
from sweep46 import *
if __name__=='__main__':
    register(sys.argv[1]);scale=int(sys.argv[2]);seconds=int(sys.argv[3])
    jobs=[]
    for label in sys.argv[4:]:
        for f in (OUT/('wave-'+label)).glob('*.json'):
            z=read(f)
            if z['nodes'] or (label=='h11' and z['move']=='G6'):continue
            path=TABLE[label]+' '+z['move']
            if piece_path(P7+moves(path)).exists():continue
            jobs.append((path,seconds,scale,''))
    run(jobs,4)
