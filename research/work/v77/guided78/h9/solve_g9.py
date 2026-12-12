from lift import *
def exactH10():
    file=OUT/'proof78coh031.json.gz'
    target=start('J10 G8 I8 G7 G10 J7 H10')
    rows=[];u,v=mask(target[::2]),mask(target[1::2])
    for batch in verify77.blocks(file,{},hashlib.sha256(),1024):
        for h,y,z in batch:
            p=bytes.fromhex(h)
            if p[:3]!=start('')or len(p)<len(target):continue
            q=p if y else p[:-1]
            if u&mask(q[::2])==u and v&mask(q[1::2])==v:rows.append([h,y,z])
    print('extracted',len(rows),flush=True)
    rows.sort(key=lambda z:len(z[0]))
    dump(BASE/'donorH10.json.gz',rows)
if __name__=='__main__':
    path=BASE/'donorH10.json.gz'
    if not path.exists():exactH10()
    transplant(path,'activeG9',start('G7 J10 I8 I10 G10 J7 G9'))
