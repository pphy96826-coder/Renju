// Selective continuation search. All candidates remain untrusted until the v75
// independent replayer checks the entire tree on the real input board.
#include "../../v76/fast/fast.cpp"
namespace {
struct Sensitive {
    bool bad[N]={};
    bool ok=true;
    int leaves=0;
    // Test whether one added White stone can change any part of a guide.
    // At a quiet node the guide contains every White point and PASS. Prune
    // neither White threats nor exceptions to the universal default child.
    void scan(Board a,Windows win,const Tree& t) {
        if(!ok)return;
        int b=t->b;bad[b]=true;
        if(t->f==-2)return;
        for(int e:t->ends)bad[e]=true;
        a.stones[b]=BLACK;
        if(mayChangeFoul(a,b)){
            // Resolve the rare recursive three ambiguities on actual one-stone
            // extensions rather than abandoning the entire sibling cohort.
            a.stones[b]=0;
            for(int w=0;w<N;w++)if(!a.stones[w]&&!bad[w]){
                a.stones[w]=WHITE;
                if(point_foul(a.stones,b))bad[w]=true;
                a.stones[w]=0;
            }
            a.stones[b]=BLACK;
        }
        win.move(b,BLACK);
        for(int i=0;i<9;i++) for(auto m=win.white3[i];m;m&=m-1) {
            int id=64*i+__builtin_ctzll(m);
            for(int p:T.lines[id].t)if(!a.stones[p])bad[p]=true;
        }
        if(t->f==-1){++leaves;return;}
        const Tree& standard=t->ch.front().second;
        for(auto&& pair:t->ch) {
            int w=pair.first;
            if(w==PASS){scan(a,win,pair.second);continue;}
            if(t->f>=0||pair.second!=standard)bad[w]=true;
            Windows next=win;
            next.move(w,WHITE);a.stones[w]=WHITE;
            scan(a,next,pair.second);a.stones[w]=0;
            if(!ok)return;
        }
    }
};
struct Extra: Hunt {
    int variant2,skipped=0,attempts=0,nreuse=0,transfers=0;
    int first=-1,refute=-1,rescues=0,mode;
    explicit Extra(uint64_t n,int s):Hunt(n),variant2(s&31),mode(s>>5){variant=s&1;}
    Tree line(Board a,const Windows& win,int h) {
        rootCounter=wins(a,WHITE);
        rootImmediate=wins(a,BLACK);
        if(!rootImmediate.empty())return make_shared<Node>(rootImmediate[0],1,-2);
        return hunt(a,win,h,variant2>>1,true);
    }
    Tree test(const Board& a,const Windows& win,int h,int b) {
        Board post=a;
        if(!allowed(a,b)||!board_play(&post,b))return {};
        if(post.reason){
            if(post.reason==FIVE&&post.winner==BLACK)return make_shared<Node>(b,1,-2);
            return {};
        }
        if(h<3||!wins(post,WHITE).empty())return {};
        auto finishes=wins(post,BLACK);
        if(finishes.size()>1)return make_shared<Node>(b,3,-1,finishes);
        if(h<5)return {};
        Windows after=win;after.move(b,BLACK);
        auto child=[&](int w){
            Board q=post;
            if(!playW(q,w))return Tree{};
            Windows next=after;
            if(w!=PASS)next.move(w,WHITE);
            auto sub=line(q,next,h-2);
            if(sub||w==PASS||!mode||h<9)return sub;
            // Rescue only a physical exceptional reply. Never manufacture a
            // recursively quiet pass default with explosive verifier costs.
            int oldMode=mode,x=attempts,y=first,z=refute;
            mode--;attempts=0;++rescues;
            Tree rescue;
            try{rescue=choose(q,h-2,-1,3,0);}
            catch(...){mode=oldMode;attempts=x;first=y;refute=w;throw;}
            mode=oldMode;attempts=x;first=y;refute=z;
            return rescue;
        };
        if(!finishes.empty()) {
            int w=finishes[0];auto sub=child(w);
            if(!sub){refute=w;return {};}
            auto t=make_shared<Node>(b,sub->d+2,w,finishes);t->ch.emplace_back(w,sub);return t;
        }
        auto guide=child(PASS);
        if(!guide){refute=PASS;return {};}
        Sensitive check;check.scan(post,after,guide);
        List hard;
        auto t=make_shared<Node>(b,guide->d+2,-3);t->ch.reserve(N+1-post.count);
        t->ch.emplace_back(PASS,guide);
        int score[N]={};
        for(int w=0;w<N;w++)if(!post.stones[w]){
            if(check.ok&&!check.bad[w]){t->ch.emplace_back(w,guide);++nreuse;continue;}
            hard.push_back(w);score[w]=threat(post,after,w)+(guide->b==w?3200:0);
            for(int i:T.touch[w])score[w]+=after.count[i]==-24?1600:after.count[i]==-16?15:0;
        }
        sort(hard.begin(),hard.end(),[&](int x,int y){return score[x]!=score[y]?score[x]>score[y]:x<y;});
        for(int w:hard) {
            auto sub=child(w);
            if(!sub){refute=w;return {};}
            t->ch.emplace_back(w,sub);t->d=max(t->d,sub->d+2);
        }
        return t;
    }
    Tree choose(const Board& a,int h,int pin,int width,int skip) {
        Windows win(a);
        auto black=wins(a,BLACK);
        if(!black.empty()){
            if(pin<0)return make_shared<Node>(black.front(),1,-2);
            if(find(black.begin(),black.end(),pin)!=black.end())return make_shared<Node>(pin,1,-2);
        }
        auto white=wins(a,WHITE);if(white.size()>1)return {};
        if(!white.empty()) {
            if(pin>=0&&pin!=white.front())return {};
            pin=white.front();
        }
        if(pin>=0){first=pin;attempts=1;return test(a,win,h,pin);}
        auto def=win.defend(a);List options;
        int score[N]={};
        for(int b=0;b<N;++b)if(allowed(a,b)){
            int s=threat(a,win,b);
            int enemy=0,n1=0,n2=0;
            for(int i:T.touch[b]){
                int c=win.count[i];n1+=c==1;n2+=c==2;
                enemy+=c==-24?95:c==-16?4:0;
            }
            if(s<1000&&!def.allows(b))continue;
            if(s<5&&!enemy)continue;
            score[b]=enemy+4*n1+15*n2+(s>=1000?140:s>=50?100:0);
            options.push_back(b);
        }
        sort(options.begin(),options.end(),[&](int x,int y){return score[x]!=score[y]?score[x]>score[y]:x<y;});
        for(int b:options){
            if(skip>0){--skip;++skipped;continue;}
            if(attempts>=width)break;
            ++attempts;first=b;refute=-1;
            if(auto z=test(a,win,h,b))return z;
        }
        return {};
    }
};
}
extern "C" const char* solve77(const uint8_t* p,int n,int bound,uint64_t budget,int lock,int s,int width,int skip) {
    if(n<2||n>34||n%2||bound<1||bound>19||lock< -1||lock>=N||(s&31)<2||(s&31)>17||s<0||s>81||width<=0||skip<0)return nullptr;
    Board a;board_init(&a);
    for(int j=0;j<n;++j){
        int b=p[j];
        if(b>=N||(!(j%2)&&!allowed(a,b))||!board_play(&a,b)||a.reason)return nullptr;
    }
    try{
        Extra z(budget,s);Tree t;bool cutoff=false;
        try{t=z.choose(a,min(bound,35-n),lock,width,skip);}
        catch(const OutOfWork&){cutoff=true;}
        ostringstream out;
        out<<"{\"ticks\":"<<z.ticks<<",\"attempts\":"<<z.attempts<<",\"first\":"<<z.first<<",\"refute\":"<<z.refute
           <<",\"rescues\":"<<z.rescues<<",\"reused\":"<<z.nreuse<<",\"hits\":"<<z.hits<<",\"cutoff\":"<<int(cutoff);
        if(t){Export doc;doc.emit(t);out<<",\"nodes\":";doc.write(out);}
        out<<'}';output=out.str();return output.c_str();
    } catch(const exception&){return nullptr;}
}
