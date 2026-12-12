// A local generator. Reuse donor moves only. Resolve changed forcing points and
// try existing sibling rows on changed White replies. Python must replay every candidate.
#include "../../v76/fast/fast.cpp"
namespace {
struct Repair : Context {
    vector<List> rows;
    int rebuilt=0,migrated=0;
    explicit Repair(uint64_t budget):Context(budget){}
    Tree extend(const Board& a, const Windows& win,int h,int id,bool root=false){
        tick();if(h<1)return {};
        if(id>=0){
            auto out=migrate(a,win,h,rows[id]);
            if(out){++migrated;return out;}
        }
        if(root)return {};
        return {};
    }
    Tree migrate(Board a,Windows win,int h,const List& v){
        int b=v[0],f=v[2];
        if(b<0||b>=N||a.stones[b]||!allowed(a,b)||!board_play(&a,b))return {};
        if(a.reason)return a.reason==FIVE&&a.winner==BLACK?make_shared<Node>(b,1,-2):Tree{};
        if(h<3||!wins(a,WHITE).empty())return {};
        auto ends=wins(a,BLACK);
        if(ends.size()>1)return make_shared<Node>(b,3,-1,ends);
        if(h<5)return {};
        win.move(b,BLACK);
        auto follow=[&](int w,int id){
            Board q=a;Windows next=win;
            if(!playW(q,w))return Tree{};
            if(w!=PASS)next.move(w,WHITE);
            if(auto t=extend(q,next,h-2,id))return t;
            if(f==-3){
                for(size_t i=3;i<v.size();i+=2)if(v[i]!=id){
                    if(auto t=extend(q,next,h-2,v[i])){
                        ++rebuilt;return t;
                    }
                }
            }
            return Tree{};

        };
        auto mapped=[&](int w){
            if(f==-3){
                for(size_t i=4;i+1<v.size();i+=2)if(v[i]==w)return v[i+1];
                return v[3];
            }
            return f>=0?v[3]:-1;
        };
        if(!ends.empty()){
            int w=ends.front();auto child=follow(w,mapped(w));if(!child)return {};
            auto r=make_shared<Node>(b,child->d+2,w,ends);
            r->ch.emplace_back(w,child);return r;
        }
        if(f!=-3)return {};
        auto guide=follow(PASS,mapped(PASS));if(!guide)return {};
        auto r=make_shared<Node>(b,guide->d+2,-3);
        r->ch.emplace_back(PASS,guide);
        Replay exam;exam.test(a,guide,win);
        List cells;int scores[N]={};
        for(int w=0;w<N;w++)if(!a.stones[w]){
            if(exam.ok&&!exam.bad[w]&&exam.stable){r->ch.emplace_back(w,guide);continue;}
            cells.push_back(w);scores[w]=(w==guide->b?5000:0);
            for(int k:T.touch[w])if(win.count[k]==-24)scores[w]+=1200;
        }
        sort(cells.begin(),cells.end(),[&](int x,int y){return scores[x]>scores[y];});
        for(int w:cells){
            auto child=follow(w,mapped(w));if(!child)return {};
            r->d=max(r->d,child->d+2);r->ch.emplace_back(w,child);
        }
        return r;
    }
};
}
extern "C" const char* repair77(const uint8_t* p,int n,const int* rows,int size,int budget){
    if(n<6||n>34||n%2||budget<=0)return nullptr;
    Board q;board_init(&q);
    for(int i=0;i<n;++i)if(p[i]>=N||!board_play(&q,p[i])||q.reason)return nullptr;
    try{
        Repair r(budget);
        for(int j=0;j<size;){
            int m=rows[j++];
            if(m<3||m>size-j||m>454)return nullptr;
            List v(rows+j,rows+j+m);
            if(v[2]==-3||v[2]>=0){
                if(m<4||m%2)return nullptr;
                for(int i=3;i<m;i+=2)if(v[i]<0||v[i]>=int(r.rows.size()))return nullptr;
            }
            r.rows.push_back(std::move(v));j+=m;
        }
        Tree t;try{t=r.extend(q,Windows(q),min(19,35-n),int(r.rows.size())-1,true);}
        catch(const OutOfWork&){}
        ostringstream out;
        out<<"["<<r.ticks<<","<<r.migrated<<","<<r.rebuilt<<",";
        if(t){Export doc;doc.emit(t);doc.write(out);}
        else out<<"null";
        out<<"]";output=out.str();return output.c_str();
    }catch(const exception&){return nullptr;}
}
