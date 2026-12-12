from improve.f7 import *
def jobs():
    for w,k in [('K13','F6'),('K13','F9'),('K13','E9'),('F5','F9'),('F12','F6'),('I5','F9')]:
        yield P+bytes([pt(w)]),0,pt(k),2200000,42
if __name__=='__main__':attempt(jobs(),'f7c')
