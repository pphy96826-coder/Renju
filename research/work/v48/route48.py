from attack48 import *
U9=P+' K11 K9'
def start():
    rules()
    sites={U9+' J9':['H10'],U9+' J7':[],U9+' I7':[]}
    book={};ps=[]
    for x,bs in sites.items():
        opts,keys=prepare((x,bs))
        if opts:book[x]=opts
        ps.extend(keys)
    atomic(J/'actions-k.json',book)
    print('K',book,list(map(seq,ps)),flush=True)
    if ps:batch('k',ps,min(8,len(ps)),68,1.7)
    check_join('k',{**book,P+' K11':['K9'],K7:['J10'],R6+' I8':['J8']})
if __name__=='__main__':start()

