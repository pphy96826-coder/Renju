"""Fork only the frozen H9 front. A conflicting private result stays in v48."""
from root48 import *
from rank48 import DB,OUT48
import shutil
def init():
    rules()
    h='7061';prior=read(HOME48/(h+'.json'));new=read(MAIN/(h+'-progress.json'))
    require(not DB.exists() and read(HOME48/'smoke13.json')['ok'] and read(HOME48/'transfer13/verified.json')['loaded']==3,'previous release')
    rank=new['ranks'];n=len(rank)
    def stage(keys):
        for k,ws in keys.items():
            old=rank.get(k,[])[:4]
            require(ws[:len(old)]==old,'changed '+k)
            if len(old)<4:rank[k]=ws
    stage({k:v for k,v in prior['ranks'].items() if len(rank.get(k,[]))<len(v) and v[:len(rank.get(k,[]))]==rank.get(k,[])})
    old=sqlite3.connect((HOME48/'select.db').as_uri()+'?mode=ro',uri=True,timeout=20)
    target=sqlite3.connect(DB)
    old.backup(target);old.close()
    target.execute('delete from ranking where h<>?',(h,))
    target.execute('delete from proof where h<>?',(h,))
    for row in read(HOME48/'sub13-check.json')['files']:
        v=read(HOME48/'retained13'/row['file'])
        p=bytes(v['graph']['path'])
        require(v['digest']==row['id']==validate(v['graph'],v['ranks'],corekey(),35).hex(),'proof')
        stage(v['ranks'])
        target.execute('insert or replace into proof values(?,?,?,?,?)',(h,board(p),v['digest'],p,v['nodes']))
        atomic(OUT48/(v['digest']+'.json'),v)
    dropped=[]
    for k,w,path in target.execute('select board,ord,path from ranking').fetchall():
        base=rank.get(k.hex(),[])[:4]
        if base!=list(w)[:len(base)]:
            dropped.append(seq(path))
            target.execute('delete from ranking where h=? and board=?',(h,k))
    copied=0
    for digest, in target.execute('select hid from proof'):
        f=OUT48/(digest+'.json')
        if not f.exists():shutil.copyfile(HOME48/'proof'/f.name,f)
        copied+=1
    target.commit();require(target.execute('pragma quick_check').fetchone()==('ok',),'fork db');target.close()
    atomic(J/(h+'.json'),dict(h=h,ranks=rank,choices=new['choices'],source=new['t'],profile=corekey().hex()))
    for f in ['starts.json','scout.json','front-q.json']+[x.name for x in HOME48.glob('actions-*.json')]:
        shutil.copyfile(HOME48/f,J/f)
    info=dict(base=n,staged=len(rank),roots=copied,quarantined=dropped,utc=time.strftime('%F %T UTC',time.gmtime()))
    atomic(J/'import49.json',info)
    print(n,len(rank),copied,len(dropped),flush=True)
if __name__=='__main__':init()


