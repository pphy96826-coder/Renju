from twin48 import *
GP=G+' F8 I7 I6';GQ=G+' F8 F9 H9'
WAVE={GP+' F9':['H9'],GP+' K9':['F9','F6'],GP+' I10':['I11'],GQ+' I7':['I6'],GQ+' G8':['I6','I7'],
      Y7+' I10 K11 L12':['J11'],Y7+' J7 I8 I7':['K11'],Y7+' J7 I8 J8':['K11'],Y7+' J7 I8 I10':['G8'],
      Q9+' I8 H6 H7':['F8'],Q9+' I8 H6 H9':['I9'],Q9+' I8 H6 I9':['F8']}
if __name__=='__main__':
    rules();ps=[];book={}
    with mp.get_context('fork').Pool(6,maxtasksperchild=3) as pool:
        for x,(opts,keys) in zip(WAVE,pool.map(prepare,WAVE.items(),chunksize=1),strict=True):
            if opts:book[x]=opts
            ps.extend(keys)
    atomic(J/'actions-e.json',book)
    jobs=list(dict.fromkeys(ps));atomic(J/'jobs-e.json',[seq(q) for q in jobs])
    print('JOBS',len(jobs),flush=True)
    batch('e',jobs,18,95,1.5)
    s=extra(['b','c','e'])
    main('east',{p:opts for p,opts in s.items() if p.startswith(('H8 G9','H8 H9'))})

