from compact import *
if __name__=='__main__':
    data=load_data(['diags'])
    for a in ['J10 J8 L8 I7 K9 I11','J10 J8 L8 I7']:
        z=closed(data,a)
        if not z:break
    q=start('J10 J8 L8')
    if q in data:
        t=data[q];print('verified',check(q.hex(),t));dump(BASE/'l8.json.gz',[[q.hex(),t,0]])
