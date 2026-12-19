"""Insert depth-bounded proof reuse and the resumable budget protocol."""
def insert(s):
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1, a
        s=s.replace(a,b)
    edit('struct Book {','#include "incremental.hpp"\nstruct Book {')
    edit('    int teachingK=5;', '''    int teachingK=5;
    // A thinning stage limits only the first L real Black turns.
    int thinFloor()const{
        return incremental::levels?max(1,rootK-incremental::levels+1):1;
    }''')
    edit('        if(topB)return solve(k,rank,result);','''        if(topB&&k>=thinFloor())return solve(k,rank,result);''')
    edit('    bool response(int k,int rank,int b,Guard&result){','''    bool response(int k,int rank,int b,Guard&result){
        // An incoming Black move has already been placed. Only an actual
        // White node whose whole continuation is below the width cut can
        // enter the ledger. The caller at rank zero needs no hidden guard.
        bool exact=incremental::tail&&b>=0&&!rank&&k>=2&&k<=rootK&&
          k>rootK-incremental::tail&&(!topB||k<=thinFloor());
        if(!exact)return choose(k,rank,b,result);
        if(incremental::edges.apply(a,k,proof)){result=Guard{};return true;}
        size_t at=proof.size();u64 before=stat.visits;
        bool ok=choose(k,rank,b,result);
        if(ok)incremental::edges.add(a,k,proof,at,stat.visits-before);
        return ok;
    }
    bool choose(int k,int rank,int b,Guard&result){''')
    edit('    if(limit&&stat.visits>limit){','''    const bool thin=topB&&k>=thinFloor();
    if(limit&&stat.visits>limit&&!incremental::resume(limit,k,stat.visits-1)){''')
    edit('bool ok=!topB&&compress','bool ok=!thin&&compress')
    edit('ordered=(topB||','ordered=(thin||')
    edit('visitN=topB?','visitN=thin?')
    edit('if(ordered&&!topB)','if(ordered&&!thin)')
    edit('        sort(idx,idx+n,','''        if(incremental::extra&&k>=rootK-1){
            // Order only. Never drop a legal obligation on the strength of the estimate.
            for(int j=0;j<n;j++){
                int b=cand[j],d=abs(b%15-7)+abs(b/15-7);
                if(incremental::extra==1)score[j]=-d;
                if(incremental::extra==2)score[j]=-score[j];
                if(incremental::extra==3)score[j]=0;
            }
        }
        sort(idx,idx+n,''')
    edit('        Stats early;', '''        Stats early;
        string cacheStem=target+"-"+to_string(serial+1);
        incremental::initJob(cacheStem,x.rootK);
        if(staged&&incremental::splitResume)abort();''')
    edit('        double secs=','''        if(!ok&&incremental::spill)incremental::edges.write(cacheStem+".ledger");
        double secs=''')
    edit('<<early.shallow<<endl;', '''<<early.shallow
        <<","<<incremental::edges.hits<<","<<incremental::edges.staged<<","<<incremental::edges.copy
        <<","<<incremental::edges.priorWork<<","<<incremental::edges.bytes
        <<","<<incremental::edges.recovered<<","<<incremental::pauses<<","<<x.limit<<endl;''')
    return s
