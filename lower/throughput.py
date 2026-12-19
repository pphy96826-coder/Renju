"""Host and search-only rolling counters. Not used in certificate verification.
SPDX-License-Identifier: GPL-3.0-only
"""
from collections import defaultdict,deque,Counter
from pathlib import Path
import os,time,json,re

def role(cmd):
    if cmd.startswith('pbrain'):return 'order'
    if cmd=='replay' or cmd.startswith('check'):return 'verify'
    if cmd in ('segments','mirror','planes','challenge','advanced','advance','masked','mapped','branch','dual','roomy','routes','hold','ideas','late','trial','stream','ahead','worker'):return 'search'
    return 'support'

def group(args,d):
    base=str(d)+'/'
    tokens=[v[len(base):]for v in args if v.startswith(base)]
    script=next((Path(v).name for v in args[:6]if v.endswith('.py')),'')
    def isdir(v):
        return bool(re.fullmatch(r'([a-zA-Z0-9_-]+/)?[a-zA-Z0-9_-]+',v))
    if script=='widen33.py' and '--out'in args:
        path=args[args.index('--out')+1]
        if path.startswith(base)and isdir(path[len(base):]):return path[len(base):]
    for s in tokens:
        if isdir(s)and re.match('^(r(29|31|33)|p(29|31|33)|ce|farm|workpool|pool(31|33)|offset(31|33))',s):return s
    return ''

def cpu_raw():
    vals=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    return sum(vals)-vals[3]-vals[4]

def processes(d):
    root=Path.cwd();procs={};uid=os.getuid()
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if p.stat().st_uid!=uid:continue
            line=(p/'stat').read_text();head,rest=line.rsplit(') ',1);f=rest.split()
            if f[0]=='Z':continue
            comm=head.split('(',1)[1];name=role(comm)
            procs[int(p.name)]=(int(f[1]),int(f[19]),int(f[11])+int(f[12]),name,comm,p)
        except (ValueError,OSError,IndexError):continue
    meta={}
    def label(pid):
        if pid in meta:return meta[pid]
        if pid not in procs:return None
        parent,_,_,_,cmd,p=procs[pid]
        meta[pid]=None
        val=None
        try:
            if (p/'cwd').readlink()==root and (cmd.startswith('python')or cmd in ('python','pypy3')):
                args=(p/'cmdline').read_bytes().decode(errors='replace').split('\0')
                if any(str(d)in a for a in args):
                    r=group(args,d)
                    script=next((Path(s).name for s in args[:6]if s.endswith('.py')),'')
                    val=(r,'attack' if script in ('attack_check.py','book_pivot.py','attack_delta.py','graft_attack.py','attack_graph.py','axis_tokens.py','mirror_attack.py')else 'support')
        except (OSError,IndexError):pass
        if val is None:val=label(parent)
        meta[pid]=val
        return val
    result={}
    for pid,(_,birth,ticks,task,cmd,p)in procs.items():
        tag=label(pid)
        if tag is not None:
            r,cat=tag
            result[(pid,birth)]=(ticks,cat if task=='support' else task,r)
    return result

def system():
    start=time.monotonic()
    return start,cpu_raw()

def window_rate(events,now,span):
    return round(sum(n for t,n in events if now-span<t<=now)/span)

class Source:
    def __init__(self,d,tag):
        self.dir=d/tag;self.tag=tag;self.offset=0;self.last={}
        self.seen=False;self.file=None;self.events=deque();self.touch=time.time()
    def locate(self):
        # One source per run. Completed records must never be added a
        # second time when the run also streams intermediate counters.
        for name in ('pulses.jsonl','pieces/pulses.jsonl','jobs.jsonl','pieces/trials.jsonl','trials.jsonl'):
            if (self.dir/name).is_file():return self.dir/name
    def read(self,now):
        if self.file is None:self.file=self.locate()
        if self.file is None:return
        pulse=self.file.name=='pulses.jsonl'
        with self.file.open('rb') as inp:
            inp.seek(self.offset)
            for line in inp:
                if not line.endswith(b'\n'):break
                self.offset+=len(line)
                try:
                    item=json.loads(line)
                    if pulse:
                        t,i,what,n=item
                        prior=self.last.get(i,0)
                        if n>prior:
                            self.events.append((t,n-prior));self.last[i]=n
                    elif self.seen:
                        n=item.get('visits',0)
                        if n>0:self.events.append((now,n))
                except (ValueError,TypeError,KeyError,IndexError,AttributeError):continue
        self.seen=True
        while self.events and self.events[0][0]<now-605:self.events.popleft()

class Load:
    def __init__(self,d):
        self.d=d;self.prev=None;self.procs={};self.sources={}
        self.online=time.time();self.track=deque()
        self.clk=os.sysconf('SC_CLK_TCK');self.count=len(os.sched_getaffinity(0))
        # Pulse timestamps survive a monitor restart. Include recently completed
        # jobs even though they no longer have a process in /proc.
        for base in (d,d/'recovered',d/'tier31'):
            for f in base.glob('*/pulses.jsonl'):
                tag=str(f.parent.relative_to(d))
                try:
                    if f.stat().st_mtime>=self.online-605 and re.fullmatch(r'((?:recovered|tier31)/)?(?:step|r|[a-z]+)[a-zA-Z0-9_-]*',tag):
                        self.sources[tag]=Source(d,tag)
                except OSError:continue
        self.reference=0
        for file in (d/'recovered').glob('*/summary.json'):
            try:
                s=json.loads(file.read_bytes())
                if s['elapsed']>120 and s['issued']>=64:
                    self.reference=max(self.reference,round(s['totals']['visits']/s['elapsed']))
            except (KeyError,OSError,ZeroDivisionError,ValueError):pass
    def sample(self):
        now=time.time();s=system();ps=processes(self.d)
        for _,_,tag in ps.values():
            if not tag:continue
            if tag not in self.sources:self.sources[tag]=Source(self.d,tag)
            self.sources[tag].touch=now
        for tag,o in list(self.sources.items()):
            if now-o.touch>610:del self.sources[tag];continue
            try:o.read(now)
            except OSError:continue
        old=self.prev;prev=self.procs;self.prev=s;self.procs=ps
        if not old:return None
        dt=s[0]-old[0];ticks=self.clk*dt
        if ticks<=0:return None
        groups=Counter();branches=Counter();busy=Counter()
        for pid,(cpu,name,tag)in ps.items():
            if pid not in prev:continue
            share=max(0,(cpu-prev[pid][0])/ticks)
            groups[name]+=share
            if name=='search':
                branches[tag or 'other']+=share
                if share>.25:busy[tag or 'other']+=1
        host=max(0,min(self.count,(s[1]-old[1])/ticks))
        self.track.append((now,host,sum(groups.values())))
        while self.track and now-self.track[0][0]>605:self.track.popleft()
        span=120
        long=600;rate_long=0;queue={}
        def average(span):
            samples=[r[1]for r in self.track if r[0]>now-span]
            return round(sum(samples)/len(samples),1)
        breakdown={};total=0;unstreamed=0
        for tag in sorted(branches.keys()|self.sources.keys()):
            o=self.sources.get(tag)
            hits=window_rate(o.events,now,span)if o else 0
            live=bool(o and o.file and o.file.name=='pulses.jsonl')
            if not live:unstreamed+=busy[tag]
            wide=window_rate(o.events,now,long) if o else 0
            rate_long+=wide
            if o and (o.dir/'load.json').exists() and not (o.dir/'summary.json').exists():
                try:
                    q=json.loads((o.dir/'load.json').read_bytes())
                    if 0<=now-q['time']<12:
                        queue[tag]={k:q[k]for k in ('active','slots','done','verified','waiting','issued')}
                except (ValueError,KeyError,OSError,TypeError):pass
            if hits or wide or branches[tag]>.1:
                breakdown[tag]=dict(cpu=round(branches[tag],1),workers=busy[tag],rate=hits,pulse=live,rate_long=wide)
                total+=hits
        return dict(now=round(now),logical=self.count,span=round(span,1),machine=round(host,1),
             program=round(sum(groups.values()),1),roles={k:round(v,1)for k,v in groups.items()},
             active=sum(busy.values()),by=breakdown,rate=total,lagging=unstreamed,reference=self.reference,
             avg=average(span),avg_long=average(long),avg_span=min(long,round(now-self.online)),
             rate_long=rate_long,span_long=long,queue=queue)
if __name__=='__main__':
    import sys
    obj=Load(Path(sys.argv[1]));obj.sample();time.sleep(2);print(json.dumps(obj.sample()))
