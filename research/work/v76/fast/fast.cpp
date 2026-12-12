#define attack oldattack
#define solve75 oldsolve
#include "../../v75/kill/search.cpp"
#undef solve75
#undef attack
namespace {
struct Hunt: Context{
    explicit Hunt(uint64_t limit):Context(limit){}
    unordered_map<string,Tree> cache;
    int variant=0;
    int threat(const Board& a,const Windows& win,int b){
        int score=0;
        for(int id:T.touch[b]){
            int n=win.count[id];
            score+=(n==3?1000:n==2?3:n==1?1:n==-24?10:0);
        }
        for(auto [p,s]:T.spans[b]){
            if(a.stones[p]||a.stones[p+5*s])continue;
            int n=0;
            for(int i=1;i<5;i++)n+=a.stones[p+i*s];
            if(n==2 && a.stones[p+s]!=WHITE && a.stones[p+2*s]!=WHITE && a.stones[p+3*s]!=WHITE && a.stones[p+4*s]!=WHITE)score+=55;
        }
        return score;
    }
    Tree vcf(const Board& a,const Windows& win,int h,bool root=false){
        if(h<3)return {};
        return solve(a,win,h,0,false,-1,root);
    }
    Tree hunt(const Board& a,const Windows& win,int h,int q,bool root=false){
        tick();++calls;
        if(h<3)return {};
        if(auto t=vcf(a,win,h,root))return t;
        if(!q||h<5)return {};
        string k=key(a,h,q,root);
        auto ii=cache.find(k);if(ii!=cache.end()){++hits;return ii->second;}
        auto save=[&](Tree t){if(cache.size()<45000)cache.emplace(std::move(k),t);return t;};
        auto counters=root?rootCounter:newEnds(a,WHITE);
        if(counters.size()>1)return save(nullptr);
        int must=counters.empty()?-1:counters.front();
        if(root&&locked>=0){if(must>=0&&must!=locked)return save(nullptr);must=locked;}
        auto defense=win.defend(a);
        auto opts=options(a,win,h,2,false,must,-1,root);
        int scores[N]={};
        for(int b:opts)scores[b]=threat(a,win,b);
        sort(opts.begin(),opts.end(),[&](int x,int y){return scores[x]!=scores[y]?scores[x]>scores[y]:x<y;});
        for(int b:opts){
            if(scores[b]<50 && b!=must && !(variant && q==1 && scores[b]>=7))continue;
            if(scores[b]<1000 && !defense.allows(b))continue;
            tick();
            Board v=a;
            if(!board_play(&v,b)||v.reason)continue;
            List ends=newEnds(v,BLACK);
            if(ends.size()>1)return save(make_shared<Node>(b,3,-1,ends));
            Windows post=win;post.move(b,BLACK);
            if(!ends.empty()){
                int w=ends[0];if(!playW(v,w))continue;
                post.move(w,WHITE);++forced;
                auto sub=hunt(v,post,h-2,q);
                if(!sub)continue;
                Tree t=make_shared<Node>(b,sub->d+2,w,ends);t->ch.emplace_back(w,sub);return save(t);
            }
            if(!defense.allows(b))continue;
            ++full;
            Board after=v;playW(after,PASS);
            auto guide=vcf(after,post,h-2);
            if(!guide)continue;
            Replay r;r.test(after,guide,post);
            Tree t=make_shared<Node>(b,guide->d+2,-3);
            t->ch.reserve(N+1-v.count);
            t->ch.emplace_back(PASS,guide);
            List hard;hard.push_back(guide->b);
            for(int w=0;w<N;w++)if(!v.stones[w] && w!=guide->b){
                if(!r.stable ||r.bad[w])hard.push_back(w);
                else t->ch.emplace_back(w,guide);
            }
            bool good=true;
            for(int w:hard){
                Board child=v;if(!playW(child,w)){good=false;break;}
                if(r.accepts(child,w,guide)){t->ch.emplace_back(w,guide);continue;}
                Windows next=post;next.move(w,WHITE);
                Tree sub=hunt(child,next,h-2,q-1);
                if(!sub){good=false;break;}
                t->d=max(t->d,2+sub->d);t->ch.emplace_back(w,sub);
            }
            if(good)return save(t);
        }
        return save(nullptr);
    }
    Tree run(const Board& a,int h,int strategy){
        Windows win(a);
        rootCounter=wins(a,WHITE);
        rootImmediate=wins(a,BLACK);
        if(!rootImmediate.empty())return solve(a,win,1,0,false,locked,true);
        variant=strategy&1;
        for(int q=1;q<=max(1,strategy>>1);q++){
            if(auto t=hunt(a,win,h,q,true))return t;
        }
        return {};
    }
};
}
extern "C" const char* solve76(const uint8_t* moves,int n,int bound,uint64_t budget,int lock,int strategy) {
    if(n<2 || n>34 || n%2 || bound<1 || bound>19 || lock< -1 || lock>=N)return nullptr;
    Board b;board_init(&b);
    for(int j=0;j<n;++j) {
        int p=moves[j];
        if(p>=N || (j%2==0 && !allowed(b,p)) || !board_play(&b,p) || b.reason)return nullptr;
    }
    auto start=chrono::steady_clock::now();
    try {
        Hunt ctx(budget);ctx.locked=lock;
        Tree result;bool stopped=false;
        try{result=ctx.run(b,min(bound,35-n),strategy);}
        catch(const OutOfWork&){stopped=true;}
        ostringstream out;
        out<<"{\"status\":\""<<(result?"WIN":"UNKNOWN")<<"\"";
        if(result){
            Export doc;doc.emit(result);
            out<<",\"nodes\":";doc.write(out);
        }
        auto us=chrono::duration_cast<chrono::microseconds>(chrono::steady_clock::now()-start).count();
        out<<",\"stats\":{\"ticks\":"<<ctx.ticks<<",\"calls\":"<<ctx.calls
           <<",\"cache\":"<<ctx.hits<<",\"forced\":"<<ctx.forced<<",\"quiet\":"<<ctx.full
           <<",\"cutoff\":"<<(stopped?"true":"false")
           <<",\"us\":"<<us<<"}}";
        output=out.str();
        return output.c_str();
    } catch(const exception&) {
        return "{\"status\":\"UNKNOWN\",\"stats\":{\"resource_error\":true}}";
    }
}
