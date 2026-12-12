// A selective proof generator. Only an independent replay and the frozen-move
// check can turn one of these guesses into evidence. See quiet78.search().
#include "../improve/improve.cpp"
namespace {
struct Answer {
    Tree t; int cost=0;
    explicit operator bool() const { return bool(t); }
};
constexpr int MODES=16;
struct Quiet: Hunt {
    int topwidth,mode,skip,attempts=0,first=-1,blocked=-1,locals=0;
    int skipped=0,vhits=0,qhits=0,unfolded=0,maxDepth=0,rejects=0; uint64_t defaulted=0;
    unordered_map<string,Answer> memo;
    unordered_map<string,Answer> lines;
    explicit Quiet(uint64_t n,int width,int flags,int offset)
        : Hunt(n),topwidth(width),mode(flags),skip(offset) {}
    struct Stop{};
    uint64_t deadline=0;
    void step() {tick();if(deadline&&ticks>deadline) throw Stop{};}
    // Below the root, generating black threats never leaves a black five
    // unblocked. White must block it or lose. White counterwins are computed
    // immediately on arrival, on the physical position, including pass cases.
    Answer fork(int b,List ends){return {make_shared<Node>(b,3,-1,std::move(ends)),1};}
    Answer force(int b,int w,Answer sub) {
        if(!sub)return {};
        Tree t=make_shared<Node>(b,sub.t->d+2,w,List{w});
        t->ch.emplace_back(w,sub.t);
        return {t,sub.cost+1};
    }
    // Legality tests are expensive. Delay them on speculative forcing
    // continuations until a winning suffix is found. No unchecked black move
    // can be returned in a positive result.
    Answer run4(const Board& a,const Windows& win,int h,int must) {
        step();
        if(h<3||must==-2)return {};
        int points[N];int cnt=0;
        unsigned char count[N]={};
        for(int i=0;i<9;i++)for(auto m=win.triples[i];m;m&=m-1){
            int id=64*i+__builtin_ctzll(m);
            for(int b:T.lines[id].t)
                if(!a.stones[b]&&(must<0||b==must)&&!count[b]++)points[cnt++]=b;
        }
        if(!cnt)return {};
        for(int i=0;i<cnt;i++){
            const int b=points[i];if(count[b]<2)continue;
            Board v=a;v.stones[b]=BLACK;v.last=b;
            auto ends=newEnds(v,BLACK);
            if(ends.size()>1&&!point_foul(a.stones,b))return fork(b,std::move(ends));
        }
        if(h<5)return {};
        string k;
        if(h>=7){
            k=key(a,h,0,false);
            auto it=lines.find(k);
            if(it!=lines.end()){++vhits;return it->second;}
        }
        Answer r;
        int scores[N];
        for(int i=0;i<cnt;i++){
            int b=points[i],s=0;
            for(int id:T.touch[b])s+=win.count[id]==2;
            scores[b]=s;
        }
        sort(points,points+cnt,[&](int x,int y){return scores[x]!=scores[y]?scores[x]>scores[y]:x<y;});
        for(int i=0;i<cnt;i++){
            int b=points[i];step();
            Board v=a;v.stones[b]=BLACK;v.last=b;++v.count;v.next=WHITE;
            auto ends=newEnds(v,BLACK);
            if(ends.size()!=1)continue;
            int w=ends[0];
            if(!playW(v,w))continue;
            Windows child=win;child.move(b,BLACK);child.move(w,WHITE);
            auto sub=run4(v,child,h-2,counter(v));
            if(sub&&!point_foul(a.stones,b)){r=force(b,w,sub);break;}
        }
        if(h>=7&&lines.size()<42000)lines.emplace(std::move(k),r);
        return r;
    }
    static int counter(const Board& a){
        auto ends=newEnds(a,WHITE);
        return ends.size()>1?-2:ends.size()==1?ends[0]:-1;
    }
    struct Options{
        List points;
        int score[N]={},kind[N]={};
    };
    // prep is a budget for quiet preparations along physical replies.
    // A pass default receives prep=0. Its own default must be a forcing line,
    // avoiding an unbounded cascade of repeated quiet subtrees on replay.
    Options moves(const Board& a,const Windows& win,int h,int must,int prep,bool root) {
        Options out;
        if(must>=0){out.points.push_back(must);return out;}
        auto defend=win.defend(a);
        auto& score=out.score;
        List candidates;
        if(root||prep){
            for(int b=0;b<N;b++)if(!a.stones[b])candidates.push_back(b);
        }else{
            // Selective forcing turns need a pair to make three, or a
            // triple to make four. Only touch those windows.
            uint8_t seen[N]={};
            for(int i=0;i<9;i++)for(auto m=win.triples[i]|win.pairs[i];m;m&=m-1){
                int id=64*i+__builtin_ctzll(m);
                for(int b:T.lines[id].t)if(!a.stones[b]&&!seen[b]){
                    seen[b]=1;candidates.push_back(b);
                }
            }
        }
        for(int b:candidates){
            int n1=0,n2=0,n3=0,e2=0,e3=0;
            for(int id:T.touch[b]){
                int c=win.count[id];
                n1+=c==1;n2+=c==2;n3+=c==3;e2+=c==-16;e3+=c==-24;
            }
            if(!n3&&(!defend.allows(b)||(!root&&!prep&&!n2)))continue;
            if(n1+n2+n3==0&&!e3)continue;
            bool live=false;
            if(!n3&&n2>1){
                for(auto [p,d]:T.spans[b]){
                    if(a.stones[p]||a.stones[p+5*d])continue;
                    int sum=0;
                    for(int j=1;j<=4;j++){
                        int c=a.stones[p+j*d];sum+=c==WHITE?8:c;
                    }
                    if(sum==2){live=true;break;}
                }
            }
            if(!n3&&!live&&!root&&(!prep||(n2<2&&!e3&&n1+3*n2<7)))continue;
            if(!n3&&h<=5&&!win.potential5(a,b))continue;
            score[b]=4*n1+16*n2+5*e2+110*e3+130*live+150*n3;
            if((mode&4)&&n3==1)score[b]-=120;
            out.kind[b]=n3?2:live?1:0;
            out.points.push_back(b);
        }
        sort(out.points.begin(),out.points.end(),[&](int x,int y){return score[x]!=score[y]?score[x]>score[y]:x<y;});
        return out;
    }
    Answer single(const Board& a,const Windows& win,int h,int b,int prep,int allowance,int rem,int depth){
        step();Board v=a;
        if(!depth&&!allowed(a,b))return {};
        v.stones[b]=BLACK;v.next=WHITE;v.last=b;++v.count;
        int triples=0;
        for(int id:T.touch[b])triples+=win.count[id]==3?1:win.count[id]==4?2:0;
        if((triples>=2||mayChangeFoul(v,b))&&point_foul(a.stones,b))return {};
        auto ends=triples?newEnds(v,BLACK):List{};
        if(ends.size()>1)return fork(b,std::move(ends));
        if(h<5||rem<2)return {};
        Windows post=win;post.move(b,BLACK);
        if(!ends.empty()){
            int w=ends[0];if(!playW(v,w))return {};
            post.move(w,WHITE);
            auto next=go(v,post,h-2,counter(v),prep,allowance,rem-1,depth+1);
            if(!depth&&!next)blocked=w;
            return force(b,w,next);
        }
        if(!allowance||rem<N+2-v.count)return {};
        if(!win.defend(a).allows(b))return {};
        ++unfolded;
        int branch=N+1-v.count;
        Board pass=v;playW(pass,PASS);
        auto guide=run4(pass,post,h-2,-1);
        if(!guide&&prep>0&&h>=7&&rem>=branch*(branch-1)){
            // A guide can be used for hundreds of siblings. Price it as if
            // every physical reply reused it, before visiting any exceptions.
            int costLimit=(rem-1)/branch;
            if(mode&1){
                // A single extra quiet attack in the pass guide is paid
                // hundreds of times at replay. Try a cheaper strategy first.
                for(int n=1;n<=min(allowance-2,3);++n){
                    guide=go(pass,post,h-2,-1,0,n,costLimit,depth+1);
                    if(guide)break;
                }
            }
            if(!guide)guide=go(pass,post,h-2,-1,0,allowance-1,costLimit,depth+1);
        }
        if(!guide){if(!depth)blocked=PASS;return {};}
        Sensitive mask;mask.scan(v,post,guide.t);
        int count=0,score[N]={};int hard[N];
        for(int w=0;w<N;w++)if(!v.stones[w]&&mask.bad[w]){
            score[w]=w==guide.t->b?3200:0;
            for(int id:T.touch[w]){
                int c=post.count[id];
                score[w]+=c==-24?2200:c==3?850:c==-16?25:c==2?20:0;
            }
            hard[count++]=w;
        }
        sort(hard,hard+count,[&](int x,int y){return score[x]!=score[y]?score[x]>score[y]:x<y;});
        // One added white stone removes an empty point at each later
        // non-forcing move. Charging every guide at the full pass cost is
        // conservative, including in the presence of deeper pass defaults.
        int defaultCount=branch-count;
        uint64_t projected=1+uint64_t(defaultCount)*guide.cost;
        if(projected+count>uint64_t(rem)){++rejects;return {};}
        int spent=int(projected);
        defaulted+=defaultCount;
        Tree t=make_shared<Node>(b,guide.t->d+2,-3);
        t->ch.emplace_back(PASS,guide.t);
        // Delay attaching repeated pointers until all exceptions are covered.
        for(int i=0;i<count;i++){
            int w=hard[i];
            Board child=v;if(!playW(child,w))return {};
            Windows sub=post;sub.move(w,WHITE);
            int room=rem-spent-(count-i-1);
            int nextPrep=prep>0?prep-1:0;
            auto x=go(child,sub,h-2,counter(child),nextPrep,allowance-1,room,depth+1);
            if(!x){if(!depth)blocked=w;return {};}
            spent+=x.cost;t->d=max(t->d,2+x.t->d);
            t->ch.emplace_back(w,x.t);
        }
        t->ch.reserve(branch);
        for(int w=0;w<N;w++)if(!v.stones[w]&&!mask.bad[w])t->ch.emplace_back(w,guide.t);
        return {t,spent};
    }
    Answer go(const Board& a,const Windows& win,int h,int must,int prep,int allowance,int rem,int depth){
        step();
        if(must==-2||h<3||rem<=0)return {};
        maxDepth=max(maxDepth,depth);
        if(depth||must<0){
            auto line=run4(a,win,h,must);
            if(line&&line.cost<=rem)return line;
        }
        if(allowance<=0||(h<5&&(depth||must<0)))return {};
        string k=key(a,h,allowance,prep!=0);k.push_back(char(prep));k.push_back(char(must+2));
        if(depth){
            auto i=memo.find(k);
            if(i!=memo.end()&&i->second.cost<=rem&&i->second){++qhits;return i->second;}
            if(i!=memo.end()&&!i->second&&i->second.cost==rem){++qhits;return {};}
        }
        auto opts=moves(a,win,h,must,prep,!depth);
        int limit=depth==0?topwidth:prep?((mode&8)?8:4):N;
        int used=0;
        Answer z;
        for(int b:opts.points){
            if(!depth&&must<0&&skipped<skip){++skipped;continue;}
            if(depth&&opts.kind[b]==0&&must<0&&++used>limit)continue;
            if(!depth){
                if(attempts>=limit)break;
                first=b;blocked=-1;attempts++;
                if(mode&2){
                    int shares=min(5,min(limit-attempts+1,int(opts.points.size())-skipped-attempts+1));
                    deadline=ticks+max(uint64_t(1000),(cap-ticks)/max(1,shares));
                }
            }
            try{
                z=single(a,win,h,b,prep,allowance,rem,depth);
            }catch(const Stop&){
                if(depth)throw;
                ++locals;deadline=0;continue;
            }
            if(z)break;
        }
        // An unsuccessful selective search under a large replay cap can
        // still miss a cheaper strategy found with a smaller cap (it may
        // choose a different pass guide). Cache misses only for this budget.
        if(depth&&memo.size()<25000)memo[k]=z?z:Answer{nullptr,rem};
        return z;
    }
};
}
extern "C" const char* quiet78(const uint8_t* p,int n,int bound,uint64_t budget,int pin,int width,int skip,int replay,int mode,int prep,int quiet){
    if(n<2||n>34||n%2||bound<1||bound>19||pin< -1||pin>=N||mode<0||mode>=MODES||width<=0||skip<0||replay<1||replay>10000000||prep<0||prep>4||quiet<1||quiet>9||!budget)return nullptr;
    Board a;board_init(&a);
    for(int j=0;j<n;j++){
        int b=p[j];if(b>=N||(!(j%2)&&!allowed(a,b))||!board_play(&a,b)||a.reason)return nullptr;
    }
    try {
        Quiet c(budget,width,mode,skip);
        Answer r;
        auto black=wins(a,BLACK),white=wins(a,WHITE);
        bool cutoff=false;
        if(!black.empty()){
            if(pin<0||find(black.begin(),black.end(),pin)!=black.end())
                r={make_shared<Node>(pin<0?black.front():pin,1,-2),1};
        }else if(!white.empty()&&(white.size()>1||(pin>=0&&pin!=white.front()))){
            // A legal prescribed first move cannot answer this counter.
        }else{
            int must=white.empty()?pin:white[0];
            try{r=c.go(a,Windows(a),min(bound,35-n),must,prep,quiet,replay,0);}
            catch(const OutOfWork&){cutoff=true;}
        }
        ostringstream out;
        out<<"{\"ticks\":"<<c.ticks<<",\"attempts\":"<<c.attempts<<",\"first\":"<<c.first
           <<",\"refute\":"<<c.blocked<<",\"localcuts\":"<<c.locals<<",\"hits\":"<<c.qhits
           <<",\"vhits\":"<<c.vhits<<",\"quiet\":"<<c.unfolded<<",\"reused\":"<<c.defaulted
           <<",\"estimate\":"<<r.cost<<",\"rejected\":"<<c.rejects<<",\"cutoff\":"<<int(cutoff);
        if(r){Export doc;doc.emit(r.t);out<<",\"nodes\":";doc.write(out);}
        out<<'}';output=out.str();return output.c_str();
    }catch(const exception&){return nullptr;}
}
