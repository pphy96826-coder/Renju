from last48 import *
P=K7+' J10'
def work():
    rules()
    book={K7:['J10'],K7+' H6 I7':['I5','H7'],P7+' I7 I6 H6':['H11','J5'],P7+' J7 H9 H10':['J11'],P7+' H6 F7 I7':['H10','J10']}
    opts,keys=prepare((K7,['J10']))
    print('J10',opts,list(map(seq,keys)),flush=True)
    ps=[]
    for q in keys:
        x=seq(q)
        book[x]=['K9'] if x==P+' K11' else []
    actions={}
    with mp.get_context('fork').Pool(6,maxtasksperchild=2) as pool:
        for x,(opts,keys) in zip(book,pool.map(prepare,book.items(),chunksize=1),strict=True):
            if opts:actions[x]=opts
            if x!=K7:ps.extend(keys)
    atomic(J/'actions-j.json',actions)
    jobs=list(dict.fromkeys(ps));atomic(J/'jobs-j.json',[seq(q) for q in jobs])
    print('JOBS',len(jobs),actions,flush=True)
    batch('j',jobs,min(len(jobs),18),65,1.5)
    actions.update({P7+' I7':['I6'],P7+' J7':['H9'],P7+' H6':['F7'],K7:['J10','H6','H7']})
    check_join('j',actions)
if __name__=='__main__':work()

