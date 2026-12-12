from front48 import *
P7=R6+' I8 J8 K7 H7';P8=R6+' E7 J10 K11 H10 D8';P9=X3+' F8 E7 D7 G5 H4'
F11=B8+' J7 K11 L12 H7';H11=Y9+' J10 G8 F8 I7'
PLAN={P7+' H6':['F7','J10'],P7+' I7':['I6','J7'],P7+' J7':['H9','F7'],R6+' I8 J8 K7':['H6'],
  P8:['G5','C9'],P9:['H7','I9'],F11+' K10':['I11'],F11+' I8':['G10'],F11+' H10':['I11'],H11+' I6':['G9'],H11+' I8':['G9'],
  Y9+' J10':['G7']}
if __name__=='__main__':
    rules();name='i';ps=[];book={}
    with mp.get_context('fork').Pool(6,maxtasksperchild=2) as pool:
        for x,(opts,keys) in zip(PLAN,pool.map(prepare,PLAN.items(),chunksize=1),strict=True):
            if opts:book[x]=opts
            ps.extend(keys)
    atomic(J/('actions-'+name+'.json'),book)
    jobs=list(dict.fromkeys(ps));atomic(J/('jobs-'+name+'.json'),[seq(q) for q in jobs])
    print('JOBS',len(jobs),flush=True)
    batch(name,jobs,18,78,1.65)
    require((J/'front-h.json').is_file(),'prior open')
    project(base+['h','i'],name)

