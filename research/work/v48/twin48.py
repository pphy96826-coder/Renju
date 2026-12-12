from h10 import *
H6=T+' J8 F8 H6';E8=H6+' G8 E8'
if __name__=='__main__':
    rules()
    with mp.get_context('fork').Pool(7) as pool:
        rows=pool.map(check,[H6,E8,T+' J8',G+' F8 I7',G+' F8 F9',G+' F8 F9 H9 I7',Y7+' I10 K11 L12'])
    atomic(J/'twin.json',dict(rows))

