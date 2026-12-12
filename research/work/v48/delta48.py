from twin48 import *
def task():
    rules()
    book={E8:['G9','F9'],H6:['G8','I7']}
    ps=[]
    for path,bs in book.items():
        _,qs=prepare((path,bs));ps.extend(qs)
    atomic(J/'actions-d.json',book)
    tasks=list(dict.fromkeys(ps))
    print('D',list(map(seq,tasks)),flush=True)
    batch('d',tasks,min(len(tasks),12) or 1,72,1.65)
    hx(['b','c','d'])
if __name__=='__main__':task()
