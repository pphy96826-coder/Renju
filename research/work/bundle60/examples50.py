"""Side-by-side geometry of verified target transfers. No remote scripts or fonts."""
from release50 import *
sys.path.insert(0,str(W/'src'))
from transfer50 import D4,REV
def build():
    examples=read50('examples.json')['records']
    for e in examples:
        p=bytes.fromhex(e['path']);e['p']=list(p);e['back']=list(D4[REV[e['sym']]][:225])
    template=(D/'pairs50.html.in').read_text()
    (D/'Reuse-v50.html').write_text(template.replace('__CASES__',json.dumps(examples,separators=(',',':'))))
if __name__=='__main__':build()
