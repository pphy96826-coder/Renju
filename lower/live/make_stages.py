"""Build the experimental solver from the frozen B25 solver. The checker is separate."""
from pathlib import Path
base=Path('src/hold.cpp')
s=base.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('struct Engine{','''struct Book {
    std::unordered_map<u64,int> response;
    u64 seen=0,accepted=0;
    int find(const Pos&a){
        auto i=response.find(a.hash());
        if(i==response.end()||!a.free.get(i->second))return -1;
        ++seen;return i->second;
    }
    void store(const Pos&a,int w){
        if(response.size()<65536)response[a.hash()]=w;
    }
};
struct Engine{
    Book *guideBook=nullptr;
    int topB=0; // Only for disposable move-ordering probes. Never exported.
    bool teach=false;
    int teachingK=5;''')
edit('    bool save(int k,int rank,Guard&result){','''    bool save(int k,int rank,Guard&result){
        // A probe must not read or write the proof transposition table.
        if(topB)return solve(k,rank,result);''')
edit('        if(!cnt)return attempt(a.free.first());','''        if(guideBook&&valid&&k-1>=teachingK){
            int w=guideBook->find(a);
            if(w>=0){h.recommended=w;local=false;}
        }
        if(!cnt)return attempt(a.free.first());''')
edit('            if(w==h.recommended)++stat.adopted;','''            if(w==h.recommended)++stat.adopted;
            if(guideBook&&valid&&k-1>=teachingK){
                if(w==h.recommended)++guideBook->accepted;
                if(teach)guideBook->store(a,w);
            }''')
edit('        bool ok=compress&&response(k,rank+1,-1,guide);','''        bool ok=!topB&&compress&&response(k,rank+1,-1,guide);''')
edit('    const bool ordered=orderK&&k>=orderK&&n>=2;', '    const bool ordered=(topB||(orderK&&k>=orderK))&&n>=2;')
edit('    for(int j=0;j<n;j++){\n        int ix=ordered?', '''    const int visitN=topB?min(n,topB):n;
    for(int j=0;j<visitN;j++){
        int ix=ordered?''')
edit('    if(ordered){\n        vector<uint8_t> linear', '    if(ordered&&!topB){\n        vector<uint8_t> linear')
edit('int main(int argc,char**argv){', '#include "stages.hpp"\nint main(int argc,char**argv){')
edit('    const int horizon=atoi(argv[1]);', '''    bool staged=false;
    if(const char*p=getenv("STAGES")){parseStages(p);staged=true;}
    const int horizon=atoi(argv[1]);''')
start=s.index('        try{\n            auto quick=x.a.finish(BLACK);')
end=s.index('        double secs=',start)
s=s[:start]+'''        Stats early;
        strictLadder=getenv("STRICT_LADDER")!=nullptr;
        if(strictLadder)earlierPrefix=target+".earlier-"+to_string(serial+1)+"-";
        if(!staged){
            try{ok=runFrom(x,pending,reply,whiteWin);}
            catch(Budget&){cap=true;}
        }else{
            ok=advance(x,pending,reply,whiteWin,cap,horizon,early);
        }
        if(pending&&ok){q.push_back(reply);++n;}
        if(x.topB)abort();
'''+s[end:]
edit('<<s.one<<endl;', '''<<s.one
        <<","<<early.used<<","<<early.warmed<<","<<early.hits<<","<<early.kept
        <<","<<early.stages<<","<<early.successStage<<","<<early.top<<","<<early.shallow<<endl;''')
edit("        Engine x(effort,wid,comp);","""        if(getenv("FRESH"))for(auto&e:sharedCache)e.k=0;
        Engine x(effort,wid,comp);""")
Path('build').mkdir(exist_ok=True)
from inject import insert
from pivot import inject_pivot
from counter import insert_counter
from precheck import insert_precheck
Path('build/advance.cpp').write_text(insert_precheck(insert_counter(inject_pivot(insert(s)))))
