"""Connect the independently checked attack ledger to the search (never to replay)."""
def insert_counter(s):
    def edit(key,value):
        nonlocal s
        assert s.count(key)==1,key
        s=s.replace(key,value)
    edit('#include <cstdio>','#include <cstdio>\n#include <memory>')
    edit('#include "incremental.hpp"','#include "incremental.hpp"\n#include "refute.hpp"\n#include "survivors.hpp"\n#include "upper_book.hpp"\n#include "order_attack.hpp"')
    edit('        if(!cnt)return attempt(a.free.first());','''        if(valid&&survivors::level[k-1]){
            Points allowed;
            if(survivors::query(a,k-1,allowed)){
                // Keep the original score and stable order of survivors.
                // New, previously unscored replies can now enter the shortlist.
                int n=0;
                for(int i=0;i<cnt;++i)if(allowed.get(sel[i]))sel[n++]=sel[i];
                cnt=n;
                allowed.each([&](int p){if(!score[p])add(p,1);});
                if(h.recommended>=0&&!allowed.get(h.recommended))h.recommended=-1;
                if(!cnt)return false;
            }
        }
        if(!cnt)return attempt(a.free.first());''')
    edit('    bool save(int k,int rank,Guard&result){','''    bool save(int k,int rank,Guard&result){
        if(!rank&&refute::levels[k]&&!(planRoot&&k==rootK)){
            int attack=refute::find(a,k);
            if(attack>=0){
                if(k==rootK)rootB=attack;
                return false;
            }
        }
        if(!rank&&upper::book.last&&!(planRoot&&k==rootK)){
            int attack=upper::book.find(a,k);
            if(attack>=0){
                if(k==rootK)rootB=attack;
                return false;
            }
        }''')
    edit('        sort(idx,idx+n,','''        if(!thin&&!rank&&!initiative::moves.empty()){
            int preferred=initiative::best(a);
            if(preferred>=0)for(int z=0;z<n;++z)if(cand[z]==preferred){
                score[z]+=1000000;++initiative::hits;break;
            }
        }
        sort(idx,idx+n,''')
    edit('        if(const char*p=getenv("ADVICE"))','''        if(const char*p=getenv("BLACK_GUIDE"))initiative::load(p);
        if(const char*p=getenv("SURVIVORS"))survivors::load(p);
        if(const char*p=getenv("LOSSES"))refute::load(p);
        if(const char*p=getenv("UPPER_POLICY"))upper::book.load(p);
        if(const char*p=getenv("ADVICE"))''')
    edit('        incremental::initJob(cacheStem,x.rootK);','''        incremental::initJob(cacheStem,x.rootK);
        initiative::hits=0;survivors::begin(x.a,horizon);refute::beginJob(x.a,horizon);upper::book.begin(horizon);''')
    edit('<<incremental::pauses<<","<<x.limit<<endl;', '<<incremental::pauses<<","<<x.limit<<","<<refute::hits<<","<<upper::book.queries<<","<<upper::book.hits<<","<<upper::book.steps<<","<<initiative::hits<<","<<survivors::hits<<endl;')
    edit('    reuse::init();',"""    reuse::init();
    if(argc==4&&string(argv[1])=="--freeze-losses"){
        try{refute::load(argv[2]);refute::packed::freeze(argv[3]);}
        catch(const exception&e){cerr<<e.what()<<endl;return 2;}
        return 0;
    }""")
    return s
