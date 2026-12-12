from sweep46 import *
import options46 as o
if __name__=='__main__':
    o.folder=OUT/'residual';o.folder.mkdir(exist_ok=False)
    o.SITES={key:TABLE['d7alt']+' '+key for key in ('F10','D8','E7','D6','G6')}
    o.SITES.update(top=TABLE['h11']+' H12',side=TABLE['h11']+' F6',low=TABLE['i6']+' G6')
    with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:pool.map(o.one,list(o.SITES),chunksize=1)
    print('END')
