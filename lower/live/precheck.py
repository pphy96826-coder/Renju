"""Optional bounded test of one recorded Black continuation before generic defense.
The probe may decline to pursue a White candidate. It cannot certify an obligation.
SPDX-License-Identifier: GPL-3.0-only
"""
def insert_precheck(s):
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    edit('struct Engine{','''namespace ahead {
    int layers=0;
    u64 allowance=0;
    void init(){
        if(auto v=getenv("PRECHECK_LAYERS"))layers=atoi(v);
        if(auto v=getenv("PRECHECK_BUDGET"))allowance=strtoull(v,nullptr,10);
        if(layers<0||layers>16||allowance>100000000)throw runtime_error("bad precheck settings");
    }
}
struct Engine{
    u64 probed=0,rejected=0,proven=0,probeWork=0;
    bool inProbe=false;
    bool testAttack(int k){
        // Only at a real AND node before planning its default response.
        const int b=initiative::best(a);
        if(b<0||!a.free.get(b)||point_foul(a.z,b))return true;
        const u64 parent=sliceEnd,used=stat.visits;
        u64 allowance=ahead::allowance;
        if(parent)allowance=min(allowance,(parent-used)/4);
        if(!allowance)return true;
        const int prevB=pathB[k],prevW=pathW[k],previous=rootB;
        const u64 previousCost=spent[k];
        const auto savedSize=proof.size();
        const Pos saved=a;
        a.set(b,BLACK);
        if(incremental::edges.get(a,k)){a=saved;return true;}
        ++probed;inProbe=true;sliceEnd=used+allowance;
        bool failed=false;
        try{
            Guard child{};
            // Cached successes require the usual unrestricted response().
            // A full ordinary solve is still required below, including the
            // actual b response if the generic proof does not cover b.
            if(response(k,0,b,child))++proven;else failed=true;
        }catch(const Slice&){}
        inProbe=false;
        probeWork+=stat.visits-used;
        a=saved;proof.resize(savedSize);sliceEnd=parent;
        rootB=previous;pathB[k]=prevB;pathW[k]=prevW;spent[k]=previousCost;
        if(failed){
            ++rejected;
            if(k==rootK)rootB=b;
            return false;
        }
        if(parent&&stat.visits>=parent)throw Slice{};
        return true;
    }''')
    edit('        Guard guide{};','''        if(ahead::layers && !rank && !topB && !inProbe && compress && k>=4 &&
           rootK-k<ahead::layers && !planRoot && !initiative::moves.empty() &&
           !testAttack(k))return false;
        Guard guide{};''')
    edit('    reuse::init();','    reuse::init();ahead::init();')
    edit('<<survivors::hits<<endl;', '''<<survivors::hits
        <<","<<x.probed<<","<<x.rejected<<","<<x.proven<<","<<x.probeWork<<endl;''')
    return s
