from weave import *
from recover import searchone
def branch():
    a=start('G7 J10 I8 I10 K11 J7 J9 K10 L10 K7 L6 K8')
    rows=load_data(['directK8-children'])
    for f in ['finalK','replyK']:
        if (BASE/(f+'.json.gz')).is_file():rows.update(load_data([f]))
    todo=[a+bytes([w])for w in bits(physical(a))if a+bytes([w])not in rows]
    print('remaining',list(map(seq,todo)))
    extra=[]
    if todo:
        with mp.get_context('fork').Pool(2)as pool:
            for h,t,c in pool.imap_unordered(searchone,todo):
                print('solved',seq(bytes.fromhex(h)[7:]),bool(t),t[-1][:3]if t else '-',flush=True)
                if t:rows[bytes.fromhex(h)]=t;extra.append([h,t,c]);dump(BASE/'finalK.json.gz',extra)
    v=closed(rows,seq(a[3:]))
    if v:
        print('verified',check(a[:-1].hex(),v))
        dump(BASE/'follow.json.gz',[[a[:-1].hex(),v,0]])
        weave('activeK11','pinch','follow')
if __name__=='__main__':branch()
