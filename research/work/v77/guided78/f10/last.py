from target import *
def target(line,bs,name):
    q=p(line)
    cases=[(23,780000,2,1),(25,1750000,3,5),(27,2100000,3,9),(29,3400000,3,1),(25,4300000,4,13)]
    logs=[]
    with mp.get_context('fork').Pool(3)as pool:
        for opts in cases:
            batch=[(q,b,*opts)for b in pos(bs)if b not in q]
            for z in pool.imap_unordered(task,batch):
                logs.append(z)
                if z[1]:
                    dump(D/(name+'.json.gz'),logs);return
    dump(D/(name+'.json.gz'),logs)
if __name__=='__main__':target(*sys.argv[1:4])
