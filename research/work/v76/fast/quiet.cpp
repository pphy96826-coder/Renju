// One extra non-forcing Black preparation. Check pass, then plausible blocks,
// then each remaining point; never use a pass as an actual White choice.
#include "fast.cpp"
namespace {
Tree prepare(Hunt& c,const Board& a,int h,int b,int strategy){
    if(h<7||!allowed(a,b))return {};
    Board post=a;
    if(!board_play(&post,b)||post.reason||!wins(post,WHITE).empty()||!wins(post,BLACK).empty())return {};
    const Windows win(post);
    c.variant=strategy&1;c.locked=-1;
    auto attack=[&](int w)->Tree{
        Board trial=post;
        if(!playW(trial,w))return {};
        Windows next=win;
        if(w!=PASS)next.move(w,WHITE);
        c.rootCounter=wins(trial,WHITE);
        c.rootImmediate.clear();
        return c.hunt(trial,next,h-2,strategy>>1,true);
    };
    auto guide=attack(PASS);if(!guide)return {};
    auto t=make_shared<Node>(b,guide->d+2,-3);
    t->ch.reserve(N+1-post.count);
    t->ch.emplace_back(PASS,guide);
    int scores[N]={};
    List options;
    for(int w=0;w<N;w++)if(!post.stones[w]){
        scores[w]=c.threat(post,win,w)+(w==guide->b?10000:0);
        for(int k:T.touch[w])if(win.count[k]==-24)scores[w]+=1200;
        options.push_back(w);
    }
    sort(options.begin(),options.end(),[&](int x,int y){return scores[x]!=scores[y]?scores[x]>scores[y]:x<y;});
    for(int w:options){
        Tree sub=attack(w);if(!sub)return {};
        t->d=max(t->d,2+sub->d);t->ch.emplace_back(w,sub);
    }
    return t;
}
}
extern "C" const char* prepare76(const uint8_t* moves,int n,int bound,uint64_t budget,int lock,int strategy) {
    if(n<2 || n>34 || n%2 || bound<1 || bound>19 || lock< 0 || lock>=N)return nullptr;
    Board b;board_init(&b);
    for(int j=0;j<n;++j) {
        int p=moves[j];
        if(p>=N || (j%2==0 && !allowed(b,p)) || !board_play(&b,p) || b.reason)return nullptr;
    }
    auto start=chrono::steady_clock::now();
    try {
        Hunt ctx(budget);ctx.locked=lock;
        Tree result;bool stopped=false;
        try{result=prepare(ctx,b,min(bound,35-n),lock,strategy);}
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
