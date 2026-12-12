from map47 import *
if __name__=='__main__':
    tasks=[]
    for k in sys.argv[2:]:
        row=getmap(k);a=MAPS[k];m=missing47(row)
        print(k,len(m),seq(bytes(m[:8])))
        for w in (m if len(m)<24 else moves('A15 H10 G12 I11 I8 J8')):
            if w in m:tasks.append((a+bytes([w]),'',37,1))
    run47(sys.argv[1],tasks,6)
