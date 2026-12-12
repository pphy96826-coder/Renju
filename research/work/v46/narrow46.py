"""Spend deeper search only on the residual obligations of an earlier sweep."""
from sweep46 import *
if __name__=='__main__':
    register(sys.argv[1]);jobs=[]
    for label in sys.argv[2:]:
        prev=set()
        for folder in ('fill-i6','extra-alt','deeper','third'):
            for f in (OUT/folder).glob('*.json'):
                prev.add(read(f)['suffix'])
        site=origin(label)
        for w in status(label)[0]:
            suf=TABLE[label]+' '+co(w)
            if sys.argv[1]=='deeper' and label=='i6' and suf in prev:continue
            jobs.append((suf,95 if label=='i6' else 55,2 if suf in prev else 1,''))
    run(jobs,5)
