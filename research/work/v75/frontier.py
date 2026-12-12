"""Export the verified frontier with one entry per distinct post-Black board."""
from ledger import *
def export():
    doc=read(OUT/'frontier.json.gz');summary=read(OUT/'combined.json')
    f=Origin();rows=[];view=[];ids=doc['nodes'];totals=Counter()
    need(doc['source']==summary['source']==SOURCE and len(ids)==len(f.order),'wrong release')
    for j,h in enumerate(f.order):
        text,left,d=ids[str(j)]
        p=bytes.fromhex(text);m=int(left,16)
        need(p==f.parents[h] and 0<=m<=ALL and not m&mask(p) and bool(d)==(not m),'invalid frontier')
        if not m:continue
        zone=area(p);rank=mask(f.ranks[h]);groups=(m&rank,m&zone&~rank,m&~zone)
        numbers=[g.bit_count()for g in groups]
        need(sum(numbers)==m.bit_count(),'partition')
        totals.update(open=1,remaining=sum(numbers),unproven8=numbers[0],missing_inner_extra=numbers[1],missing_outer=numbers[2])
        rows.append([j,cells(p[1]),len(p)+1,34-len(p),sum(numbers),*numbers,seq(p),*(seq(bits(g))for g in groups),text])
        view.append([j,list(p),*[list(bits(g))for g in groups]])
    need(all(summary['total'][k]==v for k,v in totals.items()),'ledger mismatch')
    byid={row[0]:row for row in view}
    rows.sort(key=lambda r:(r[4],-r[2],r[0]))
    with (ART/'Remaining-v75.csv').open('w',encoding='utf-8-sig',newline='')as file:
        writer=csv.writer(file)
        writer.writerow(['父盘编号','代表白二','当前白手数','白落后余手上限','待证白应','原八应内','区内八应外','生成区外','代表棋序','原八应内待证','区内额外待证','区外待证','棋序hex'])
        writer.writerows(rows)
    table={'totals':summary['total'],'rows':[byid[r[0]]for r in rows],'openings':[cells(r['p'][1])for r in f.data['roots']]}
    page=(HERE/'frontier.html').read_text().replace('__DATA__',json.dumps(table,separators=(',',':')))
    (ART/'Tree-v75.html').write_text(page,encoding='utf-8')
    print('FRONTIER',dict(totals))
if __name__=='__main__':export()
