// SPDX-License-Identifier: GPL-3.0-only
// A restricted Black probe may supply a move-order hint only. Each full
// witness is generated in an unrestricted engine and independently checked.
bool strictLadder=false;
string earlierPrefix;
struct Stats{
    u64 used=0,warmed=0,hits=0,kept=0,stages=0,successStage=0,top=0,shallow=0;
};
struct Stage{int through,black,white,share;};
vector<Stage> stages;
void parseStages(string text){
    for(char &c:text)if(c==':'||c==',')c=' ';
    istringstream src(text);
    int t,b,w,p,total=0;
    while(src>>t){
        if(!(src>>b>>w>>p)||t<0||t>35||(t&&!(t&1))||b<0||b>16||w<1||w>225||p<1||p>95)abort();
        total+=p;if(total>=100)abort();
        stages.push_back({t,b,w,p});
    }
    if(stages.empty()||!src.eof())abort();
}
bool runFrom(Engine&x,bool pending,int&reply,bool &winning){
    int k=x.rootK;
    bool ok=false;reply=-1;winning=false;
    auto quick=x.a.finish(BLACK);
    Guard r;
    if(pending){
        reply=x.a.finish(WHITE).first();
        if(reply>=0)return winning=true;
        if(quick.count()>=2){x.rootB=quick.first();return false;}
        if(quick.count()==1){
            reply=quick.first();x.a.set(reply,WHITE);
            ok=x.save(k,0,r);
        }else{
            ok=x.response(k+1,0,x.stem.back(),r);
            if(ok){reply=x.proof.front();x.proof.erase(x.proof.begin());}
        }
    }else if(quick.count())x.rootB=quick.first();
    else ok=x.save(k,0,r);
    return ok;
}
bool advance(Engine&x,bool pending,int&reply,bool&winning,bool&cap,int horizon,Stats&prev){
    if(planRoot||!x.limit||x.topB)abort();
    const u64 budget=x.limit;
    Book recommendations;
    auto stats=[&](){
        prev.warmed=recommendations.response.size();
        prev.hits=recommendations.seen;
        prev.kept=recommendations.accepted;
    };
    for(const auto&s:stages){
        int end=s.through?s.through:horizon;
        if(end>horizon||end<=int(x.stem.size())){
            if(strictLadder)abort();
            continue;
        }
        if(!strictLadder&&budget<=prev.used+10)continue;
        u64 piece=strictLadder ? budget-prev.used : min((budget*s.share)/100,budget-prev.used-2);
        if(strictLadder&&(s.black||end>=horizon))abort();
        if(piece<1)continue;
        Engine probe(piece,s.white,x.compress);
        probe.stem=x.stem;probe.a=x.a;
        probe.rootK=(end-int(x.stem.size())+1)/2;
        probe.guideBook=&recommendations;
        probe.teach=true;probe.topB=s.black;
        int w=-1;bool win=false,ok=false;
        try{ok=runFrom(probe,pending,w,win);}
        catch(Budget&){ok=false;}
        ++prev.stages;
        ++incremental::stages;
        if(incremental::reset)for(auto&e:sharedCache)e.k=0;
        if(probe.topB)prev.top+=probe.stat.visits;
        else if(end<horizon)prev.shallow+=probe.stat.visits;
        if(strictLadder){
            // No shallow witness counts for the final horizon.
            if(!ok||probe.stat.visits+prev.used>=budget){
                cap=probe.stat.visits>=piece||probe.stat.visits+prev.used>=budget;
                x.stat.visits=prev.used+probe.stat.visits;stats();return false;
            }
            ofstream out(earlierPrefix+to_string(end),ios::binary);
            if(!out)abort();
            out<<(win?"H35w ":"H35c ")<<end<<' '<<probe.stem.size()+int(pending);
            for(int pt:probe.stem)out<<' '<<pt;
            if(pending)out<<' '<<w;
            out<<'\n';out.write(reinterpret_cast<const char*>(probe.proof.data()),probe.proof.size());
            out.close();if(!out)abort();
        }
        if(ok&&probe.topB==0&&end==horizon){
            // An early exit is possible only with a complete certificate.
            x.proof.swap(probe.proof);x.stat=probe.stat;
            x.stat.visits+=prev.used;x.hits=probe.hits;
            x.reused=probe.reused;x.failHits=probe.failHits;
            reply=w;winning=win;prev.successStage=prev.stages;
            stats();return true;
        }
        prev.used+=probe.stat.visits;
    }
    x.limit=budget-prev.used;
    x.guideBook=&recommendations;
    bool success=false;
    try{success=runFrom(x,pending,reply,winning);}
    catch(Budget&){cap=true;}
    x.stat.visits+=prev.used;
    if(success)prev.successStage=prev.stages+1;
    stats();x.guideBook=nullptr;
    return success;
}
