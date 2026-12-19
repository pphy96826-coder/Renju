"""Prefer trying an alternative before one deep white reply takes the whole batch.
Changes order and the number of White proposals only. All black continuations retained.
SPDX-License-Identifier: GPL-3.0-only
"""
def inject_pivot(s):
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    edit('struct Book {','''namespace pivot {
    int top=0, second=0, sample=3,divisor=0;
    bool log=false;
    int lateWidth=0,lateK=7,lateAll=0;
    void init(){
        if(auto v=getenv("WHITE_ROOT"))top=atoi(v);
        if(auto v=getenv("WHITE_NEXT"))second=atoi(v);
        if(auto v=getenv("SCOUT_N"))sample=atoi(v);
        if(auto v=getenv("SCOUT_DIV"))divisor=atoi(v);
        log=getenv("PIVOT_LOG")!=nullptr;
        if(auto p=getenv("LATE_WIDTH"))lateWidth=atoi(p);
        if(auto p=getenv("LATE_K"))lateK=atoi(p);
        if(auto p=getenv("LATE_VIRTUAL"))lateAll=atoi(p);
        if(lateWidth<0||lateWidth>N||lateK<2||lateK>17)abort();
        if(top<0||top>N||second<0||second>N||sample<1||sample>N||divisor<0||divisor>128)abort();
    }
}
struct Book {''')
    edit('    int count=min(width,cnt);','''    int widthHere=width;
        if(valid&&k==rootK+1)widthHere=max(width,pivot::top);
        if(valid&&k==rootK)widthHere=max(width,pivot::second);
        // Extra candidates are considered only after the ordinary list
        // fails. The default keeps all scheduling and proof bytes unchanged.
        if((valid||pivot::lateAll)&&k<=pivot::lateK)widthHere=max(widthHere,pivot::lateWidth);
        int count=min(widthHere,cnt);''')
    edit('        auto attempt=[&](int w){','''        auto attempt=[&](int w){
            const bool reporting=pivot::log&&k==rootK+1&&!rank;
            if(reporting){rootB=-1;pathB[rootK]=-1;}
            u64 started=stat.visits;
            auto note=[&](const char*why){
                if(reporting){
                    int last=rootB>=0?rootB:pathB[rootK];
                    cerr<<"PIVOT "<<w<<" "<<why<<" "<<last<<" "<<stat.visits-started<<endl;
                }
            };''')
    edit('            bool success=save(k-1,rank,child);','''            bool success;
            if(reporting){
                try{success=save(k-1,rank,child);}
                catch(const Slice&){note("slice");throw;}
                catch(const Budget&){note("cap");throw;}
                note(success?"proved":"failed");
            }else success=save(k-1,rank,child);''')
    edit('        bool slicing=valid&&quantum&&!sliceEnd&&k-1>=sliceK&&count>1;\n        int retry[3],pending=0;', '''        const u64 parentEnd=sliceEnd;
        const bool nested=pivot::divisor&&k==rootK&&parentEnd;
        u64 piece=quantum;
        if(pivot::divisor&&k<=rootK)piece=max<u64>(1,quantum/pivot::divisor);
        bool slicing=valid&&piece&&(!parentEnd||nested)&&k-1>=sliceK&&count>1;
        const int tries=k>rootK?pivot::sample:3;
        int retry[N],pending=0;''')
    edit('if(slicing&&m<3){','if(slicing&&m<tries){')
    edit('}else if(m<3||!pending){','}else if(m<tries||!pending){')
    edit('if(pending)for(int j=3;j<count;j++){','if(pending)for(int j=tries;j<count;j++){')
    edit('                sliceEnd=stat.visits+quantum;','''                sliceEnd=stat.visits+piece;
                if(parentEnd)sliceEnd=min(sliceEnd,parentEnd);''')
    edit('bool ok=attempt(sel[m]);sliceEnd=0;','bool ok=attempt(sel[m]);sliceEnd=parentEnd;')
    edit('a=snapshot;proof.resize(bytes);sliceEnd=0;', '''a=snapshot;proof.resize(bytes);sliceEnd=parentEnd;
                    if(parentEnd&&stat.visits>=parentEnd)throw;''')
    edit('    bool staged=false;', '''    pivot::init();
    bool staged=false;''')
    return s
