"""Optional engine adapter. Provides candidates and scores only."""
import queue, re, subprocess, threading, time
from pathlib import Path
PASS=225
def board(p):
    return (bytes(sorted(p[::2])), bytes(sorted(p[1::2])))
MOVE=re.compile(r'(\d+),(\d+)')
class Engine:
 def __init__(self,exe):
  self.exe=Path(exe).resolve()
  self.q=queue.Queue()
  self.p=subprocess.Popen([str(self.exe)],cwd=self.exe.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
  def read():
   for m in self.p.stdout:self.q.put(m.strip())
   self.q.put(None)
  threading.Thread(target=read,daemon=True).start()
 def send(self,line):self.p.stdin.write(line+'\n');self.p.stdin.flush()
 def read(self,check,sec):
  deadline=time.monotonic()+sec
  while time.monotonic()<deadline:
   try:s=self.q.get(timeout=max(.01,deadline-time.monotonic()))
   except queue.Empty:break
   if s is None:raise RuntimeError('engine exited')
   if check(s):return s
  raise TimeoutError('Rapfi reply exceeded deadline')
 def close(self):
  try:self.send('END');self.p.wait(timeout=3)
  except (OSError,subprocess.SubprocessError):
   self.p.kill();self.p.wait()
F=1_200_000;TIME=2800
MP=re.compile(r'^MESSAGE \((\d+)\) (\S+) \| (\d+)-(\d+) \| (.*)$')
SL=re.compile(r'^MESSAGE (?:Depth|Speed).*?\bDepth (\d+)-(\d+) \| Eval (\S+)') # final summary
DL=re.compile(r'^MESSAGE Depth (\d+)-(\d+) \| Eval (\S+) \| Time [^|]+ \| (.*)$')
TOKEN=re.compile(r'\b([A-O])([1-9]|1[0-5])\b')
def scalar(v):
 if not v:return None
 try:return int(v)
 except ValueError:
  x=re.fullmatch(r'([+-]?)M(\d+)',v)
  if not x:return None
  return (-1 if x[1]=='-' else 1)*(100000-int(x[2]))
def pv(s):
 return [(int(y)-1)*15+ord(x)-65 for x,y in TOKEN.findall(s)]
class Deep(Engine):
 def query(self,p,k=5,ms=TIME,max_node=F,allowed=None,reuse_tt=False,mode='nbest'):
  assert p and p[0]==112 and len(set(p))==len(p) and all(z<=225 for z in p)
  avail=set(range(225))-set(p)
  avail=avail if allowed is None else avail&set(allowed)
  if not avail:return []
  cap=getattr(self,'game_ply_cap',None)
  assert mode in ('nbest','defend')
  key=(board(p),len(p)%2,cap,tuple(sorted(avail)),mode)
  warm=bool(reuse_tt and getattr(self,'_tt_scope',None)==key)
  self.last_warm=warm
  self._tt_scope=None
  early=[]
  if not warm:
   # Rule must precede START to load the correct Renju evaluator.
   self.send('INFO rule 4\nINFO thread_num 1')
   self.send('START 15')
   def start_line(s):
    early.append(s)
    return s=='OK'
   self.read(start_line,14)
   if any(s.startswith('ERROR Evaluator') for s in early):
    raise RuntimeError('Renju evaluator initialization: '+str(early[-5:]))
   if cap is not None:self.send(f'INFO MAX_MOVES {int(cap)}')
  self.send(f'INFO timeout_turn {ms}\nINFO timeout_match 0\nINFO pondering 0\nINFO max_node {max_node}')
  if not warm:self.send('YXHASHCLEAR')
  # YXNBEST plays its result. Restore the requested board and exclusions
  # before every analysis, but don't reset the hash in the compatible case.
  z=[(f'{x%15},{x//15}' if x!=PASS else '-1,-1')+f',{1 if i%2==len(p)%2 else 2}' for i,x in enumerate(p)]
  self.send('YXBOARD\n'+'\n'.join(z)+'\nDONE\nYXBLOCKRESET')
  denied=sorted((set(range(225))-set(p))-avail)
  if denied:self.send('YXBLOCK\n'+'\n'.join(f'{x%15},{x//15}' for x in denied)+'\nDONE')
  self.send('YXSEARCHDEFEND' if mode=='defend' else 'YXNBEST '+str(min(k,len(avail))))
  rows={};tail={};errors=[];loaded=[]
  def record(s):
   if s.startswith('ERROR'):errors.append(s)
   if 'mix9svq nnue: load weight' in s:loaded.append(s)
   m=MP.fullmatch(s)
   if m:
    i,v,dep,sel,line=m.groups();a=pv(line)
    if a and a[0] in avail:rows[int(i)]=dict(move=a[0],depth=int(dep),sel=int(sel),eval=v,pv=a)
   m=DL.fullmatch(s)
   if m:
    dep,sel,v,line=m.groups();a=pv(line)
    if a and a[0] in avail:tail[a[0]]=dict(move=a[0],depth=int(dep),sel=int(sel),eval=v,pv=a)
   m=SL.search(s)
   if m:
    dep,sel,v=m.groups();tail[-1]=dict(depth=int(dep),sel=int(sel),eval=v)
   return bool(MOVE.fullmatch(s))
  response=self.read(record,ms/1000+11)
  if errors:raise RuntimeError('Rapfi protocol: '+str(errors[:3]))
  self.load_log=set(getattr(self,'load_log',set()))|set(loaded)|{s for s in early if 'mix9svq nnue: load weight' in s}
  if not all(any(n in s for s in self.load_log) for n in ('renju_bs15_black','renju_bs15_white')):raise RuntimeError('Renju neural weights were not both loaded')
  x,y=map(int,response.split(','));move=y*15+x
  self.last_candidates=len({i['move'] for i in rows.values()}|({move} if move in avail else set()))
  have=[i for _,i in sorted(rows.items())]
  have=[tail.get(x['move'],x) if tail.get(x['move'],{}).get('depth',-1)>=x['depth'] else x for x in have]
  if move in avail:
   tip=next((a for a in have if a['move']==move),tail.get(move,dict(move=move,pv=[move],depth=0,sel=0,eval=None)))
   meta=tail.get(-1)
   if meta and meta['depth']>=tip['depth']:tip=tip|meta
   have=[tip]+[r for r in have if r['move']!=move]
  if reuse_tt:
   self._tt_scope=key
   have=list({a['move']:a for a in reversed(have)}.values())[::-1]
  return have[:k]
