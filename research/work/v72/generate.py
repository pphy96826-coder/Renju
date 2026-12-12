from pathlib import Path
s=Path('mate10.cpp').read_text()
s=s.replace('    bool complete=false;','    bool complete=false;\n    int locked=-1;')
s=s.replace('if(!immediate.empty())return store(make_shared<Node>(immediate[0],1,-2));','''if(!immediate.empty()){
                if(locked>=0 && find(immediate.begin(),immediate.end(),locked)==immediate.end()){
                    return store(nullptr); // Inconclusive for a different prescribed move.
                }
                return store(make_shared<Node>(locked>=0 ? locked : immediate[0],1,-2));
            }''')
s=s.replace('        for(int b:opts){','''        for(int b:opts){
            if(root && locked>=0 && b!=locked)continue;''')
s=s.replace('extern "C" const char* mate10(', 'extern "C" const char* probe10(').replace('int hint,int detail){','int hint,int detail,int locked){')
s=s.replace('hint>=225)return nullptr;', 'hint>=225 || locked< -1 || locked>=225)return nullptr;')
s=s.replace('Context s(budget);Tree z;', 'Context s(budget);s.locked=locked;Tree z;').replace('35-size),mode,hint)', '35-size),mode,locked>=0?locked:hint)').replace('s.complete?"NO_WIN"','(s.complete && locked<0)?"NO_WIN"')
s=s[:s.index('void emit(')]+r'''// Emit canonical JSON directly so a compact leaf can hash it without
// constructing or sorting several hundred Python dictionaries.
struct Canonical {
    string numbers[PASS+4];
    int order[PASS+1];
    Canonical(){
        for(int n=-3;n<=PASS;++n)numbers[3+n]=to_string(n);
        for(int n=0;n<=PASS;++n)order[n]=n;
        sort(order,order+PASS+1,[this](int a,int b){return numbers[3+a]<numbers[3+b];});
    }
    void emit(string& s,const Node* z)const{
        s+="{\\"b\\":";s+=numbers[3+z->b];s+=",\\"d\\":";s+=numbers[3+z->d];
        s+=",\\"f\\":";s+=numbers[3+z->f];s+=",\\"w\\":{";
        bool first=true;
        auto append=[&](int w,const Node* v){
            if(!first)s+=',';
            first=false;s+='"';s+=numbers[3+w];s+="\\":";emit(s,v);
        };
        if(z->ch.size()==1)append(z->ch[0].first,z->ch[0].second.get());
        else if(!z->ch.empty()){
            const Node* links[PASS+1]={};
            for(const auto& e:z->ch)links[e.first]=e.second.get();
            for(int w:order)if(links[w])append(w,links[w]);
        }
        s+="},\\"wins\\":[";first=true;
        for(int w:z->ends){if(!first)s+=',';first=false;s+=numbers[3+w];}
        s+="]}";
    }
};
const Canonical canonical;
'''+s[s.index('thread_local string output;'):]
s=s[:s.index('    if(z){out<<')]+r'''    if(z)out<<",\\"b\\":"<<z->b<<",\\"d\\":"<<z->d;
    output=out.str();
    if(z && detail){output+=",\\"proof\\":";canonical.emit(output,z.get());}
    output+='}';return output.c_str();
}
extern "C" const char* mate10(const uint8_t* moves,int size,int bound,uint64_t budget,int mode,int hint,int detail){
    return probe10(moves,size,bound,budget,mode,hint,detail,-1);
}
'''
Path('mate10.cpp').write_text(s)
p=Path('short70.py');s=p.read_text()
s=s.replace('def solve(p,budget=6000,mode=2,hint=-1,limit=10,detail=False):','''lib.probe10.argtypes=lib.mate10.argtypes+[C.c_int]
lib.probe10.restype=C.c_char_p
def solve(p,budget=100000,mode=2,hint=-1,limit=10,detail=False,locked=-1):
    """Use locked to check a supplied first Black move, never replace it."""
    if any(type(x)!=int for x in (mode,hint,limit,locked)) or not -1<=locked<225:raise ValueError('invalid options')''')
s=s.replace('res=lib.mate10(p,len(p),limit,budget,mode,hint,int(detail))','res=lib.probe10(p,len(p),limit,budget,mode,hint,int(bool(detail)),locked)')
s=s.replace('    return dict(p=p.hex(),limit=min(limit,35-len(p)),budget=budget,mode=mode,hint=hint,**json.loads(res))','''    common=dict(p=p.hex(),limit=min(limit,35-len(p)),budget=budget,mode=mode,hint=hint,locked=locked)
    if detail=='compact':
        head,tag,body=res.partition(b',"proof":')
        if tag:
            doc=dict(**common,**json.loads(head+b'}'))
            doc['token']=token(doc,hashlib.sha256(memoryview(body)[:-1]).hexdigest())
            return doc
    return dict(**common,**json.loads(res))
def token(d,digest):
    return dict(mate10=VERSION,**{k:d[k] for k in ('p','limit','budget','mode','hint','locked','b','d')},digest=digest)''')
s=s[:s.index('    return dict(mate10=',s.index('def leaf(d):'))]+'''    return token(d,hashlib.sha256(encoded(d['proof'])).hexdigest())
'''+s[s.index('def reopen'):]
s=s.replace("('budget','limit','mode','hint')","('budget','limit','mode','hint','locked')").replace('default=6000','default=100000')
s=s.replace("    ap.add_argument('--proof'", "    ap.add_argument('--lock',help='require this first Black move')\n    ap.add_argument('--proof'").replace('limit=args.limit,mode=args.mode,detail=True)','limit=args.limit,mode=args.mode,detail=True,locked=cell(args.lock) if args.lock else -1)')
p.write_text(s)
p=Path('compare71.py');s=p.read_text().replace("mode=2,budget=100000,detail=True","mode=2,budget=100000,detail='compact'").replace("marker=short.leaf(z) if z['status']=='WIN' else None","marker=z.pop('token',None)")
Path('compare72.py').write_text(s)
