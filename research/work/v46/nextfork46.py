from sweep46 import *
if __name__=='__main__':
    register('forks')
    tasks=[]
    for label in ['i5','i5e10','i5d11']:
        for k in gather(label):
            if k in moves('E10 D11'):continue
            tasks.append((TABLE[label]+' '+co(k),64,2,''))
    for tag in ['f5e10','f5d11']:
        for v in ('A15','G11','H10','J8'):tasks.append((TABLE[tag]+' '+v,48,1,''))
    run(tasks,4)
