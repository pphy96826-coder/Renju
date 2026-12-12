from sweep46 import *
if __name__=='__main__':
    register('tactics')
    jobs=[]
    for x in ('D8','E7','G6','F10','D6','low'):
        tag=read(OUT/'residual'/(x+'.json'))
        prefix=seq(moves(tag['path'])[7:])
        jobs.append((prefix,140,5,tag['rows'][0]['b']))
    run(jobs,4)
