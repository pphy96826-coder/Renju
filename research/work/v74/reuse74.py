"""Short tactical attempts on target positions, including local and rotated hints."""
from drive74 import *
import hunt74,sweep74
class Reuse(sweep74.Scout):
    def solve(self,p,end):
        info=hunt74.hints.get(rt(p),{})
        self.priority_move=info.get('long_move') if isinstance(info,dict) else None
        if self.aim==p and not self.lookup(p) and board(p) not in self.pins and not self.test:
            block=tactic.block(p)
            tried=0
            for b,label in self.options:
                if b in self.skip or b in p or not V.in_area(b,p) or block is not None and b!=block:continue
                if tried>=2 or time.monotonic()>end-.5:break
                self.counts['attempt_'+label]+=1;tried+=1
                try:r=checked(p,budget=4500,mode=2,limit=10,locked=b)
                except ValueError:
                    self.counts['hint_rejected']+=1;continue
                if r['status']=='WIN':
                    require(r['token']['b']==b and rt(bytes.fromhex(r['token']['p']))==rt(p),'changed donor target')
                    t=Short(r['token']);self.memo[rt(p)]=t;self.remember(p)
                    self.counts['proof_'+label]+=1
                    return t
        return super().solve(p,end)
    def visit(self,p,end,donor,pv,depth):
        b=self.priority_move
        if depth==0 and p==self.aim and b is not None and b not in self.skip and b not in p and board(p) not in self.pins and tactic.block(p) is None and V.in_area(b,p):
            pv=[b];self.counts['long_hints']+=1
        return super().visit(p,end,donor,pv,depth)
