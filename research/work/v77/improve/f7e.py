from improve.f7 import *
def jobs():
    for w in ('I10','K9','G8','I5'):
        for k in ('H9','F8','G8','H7','G6','F9','I8','H6'):
            if w==k:continue
            yield P+bytes([pt(w)]),0,pt(k),260000,72
if __name__=='__main__':attempt(jobs(),'f7e')
