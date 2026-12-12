from copy import deepcopy
from complete import check_complete,read,ROOT

def rejected(x):
    try:check_complete(x)
    except ValueError:return
    raise ValueError('invalid mutation accepted')

def test():
    cases=read(ROOT/'full.json.gz')
    need=cases[0]
    t=deepcopy(need);t[3][0][1].pop();rejected([t])
    t=deepcopy(need);t[3][0][1].append(t[3][0][1][0]);rejected([t])
    t=deepcopy(need);t[4]-=2;rejected([t])
    t=deepcopy(need);t[3][0][0]['sha256']='0'*64;rejected([t])
    t=deepcopy(need);t[2]=225;rejected([t])
    print('rejected 5 malformed receipts')
if __name__=='__main__':test()
