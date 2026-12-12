from recover import *
def fill(name):
    acts=read(BASE/(name+'-actions.json'))
    byq=load_data([name]);rows=[]
    missing=list(dict.fromkeys(bytes.fromhex(h)+bytes([w])for h,ws in acts.items()for w in ws if bytes.fromhex(h)+bytes([w])not in byq and not any(v.startswith(h+bytes([w]).hex())for v in acts)))
    print('missing',len(missing),flush=True)
    with mp.get_context('fork').Pool(3)as pool:
        for h,t,c in pool.imap_unordered(searchone,missing):
            print('result',seq(bytes.fromhex(h)[3:]),bool(t),flush=True)
            if t:
                rows.append([h,t,c]);dump(BASE/(name+'-fill.json.gz'),rows)
if __name__=='__main__':fill(sys.argv[1])
