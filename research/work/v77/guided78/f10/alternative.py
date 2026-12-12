from spine import *
if __name__=='__main__':
    qs=['J9 I8 K8 F8 G8 I9 I10','J9 I9 I8 G7 J10','J9 I7 K8','J9 H6 K8 I7 K9','J9 H6 K8 H7 H9','J9 H6 K8']
    with mp.get_context('fork').Pool(3)as pool:pool.map(explore,[('alt'+str(i),p(z))for i,z in enumerate(qs)])
