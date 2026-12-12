from compact import *
def win():
    data=load_data(['diags','corners'])
    for a in ['J10 J8 J11 K7 L6 I7 J13 J12','J10 J8 J11 K7 L6 I7 J12 J13','J10 J8 J11 K7 L6 I7','J10 J8 J11 K7']:
        z=closed(data,a)
        if not z:break
    q=start('J10 J8 J11')
    if q in data:
        t=data[q];print('verified',check(q.hex(),t));dump(BASE/'j11.json.gz',[[q.hex(),t,0]])
if __name__=='__main__':win()
