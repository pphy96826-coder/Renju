from improve.f7 import *
F7=read(OUT/'s3.json.gz')
def jobs():
 for k in ('F6','F9','E9','G6','E8','H6'):
  for w in ('K13','I10','I5','F5'):
    yield P+bytes([pt(w)]),0,pt(k),490000,42
if __name__=='__main__':attempt(jobs(),'f7b')
