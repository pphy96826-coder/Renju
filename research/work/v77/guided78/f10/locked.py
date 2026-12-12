from target import *
if __name__=='__main__':
    jobs=[]
    for base,bs in [('H10 J9 G10','I10 E10'),('H10 J9 J7','I10 I8'),('H10 H6 G10','I10 E10'),('H10 J6 G10','I10 E10'),
                    ('H10 H6 I10','G10 J10'),('H10 J6 I10','G10 J10'),('J9 H6 K9','I7 I8'),('J9 H6 K8','I7 K9'),('J9 H6 I7','I8 I9'),
                    ('H10 I7 G10','I10'),('J9 I9 I8','G7 H10'),('J9 I7 K8','K9 H6'),('J9 I8 K8','G8'),('H10 I8 K8','G8')]:
        for b in pos(bs):jobs.append((p(base),b,25,1450000,3,5))
    with mp.get_context('fork').Pool(3)as pool:run(pool,jobs,'locked')
