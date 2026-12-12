// Reuse the proven candidate generator. Do not modify v73's public ten-ply API.
#include "../../v73/mate10.cpp"
#include <map>
#include <stdexcept>
namespace {
// Prefer a forcing continuation before spending most of the budget on
// quiet attacks. At one to nine plies retain the established move ordering.
Tree attack(Context& c,const Board& b,int h,int lock) {
    if(h<=10)return c.query(b,h,2,lock);
    Windows windows(b);
    c.rootCounter=wins(b,WHITE);
    c.rootImmediate=wins(b,BLACK);
    for(int d=1;d<=h;d+=2){
        if(auto line=c.solve(b,windows,d,0,false,lock,true))return line;
        if(d==1 && !c.rootImmediate.empty())return {};
    }
    for(int d=5;d<=h;d+=2){
        if(auto t=c.solve(b,windows,d,1,false,lock,true))return t;
    }
    for(int d=7;d<=h;d+=2){
        if(auto t=c.solve(b,windows,d,(d-1)/2,false,lock,true))return t;
    }
    return {};
}
struct Export {
    // Child values reference rows. Quiet nodes encode PASS as their default,
    // overriding it only where the chosen strategy differs on a physical reply.
    vector<List> rows;
    map<List,int> unique;
    unordered_map<const Node*,int> ptr;
    int emit(const Tree& t) {
        if (auto i=ptr.find(t.get());i!=ptr.end()) return i->second;
        List v={t->b,t->d,t->f};
        if(t->f>=0){
            if(t->ch.size()!=1 || t->ch[0].first!=t->f)throw logic_error("bad block");
            v.push_back(emit(t->ch[0].second));
        } else if(t->f==-3){
            int byWhite[PASS+1];
            fill_n(byWhite,PASS+1,-1);
            for (const auto& e:t->ch) byWhite[e.first]=emit(e.second);
            int other=byWhite[PASS];
            if(other<0)throw logic_error("no pass");
            v.push_back(other);
            for (int w=0;w<N;w++) if(byWhite[w]>=0 && byWhite[w]!=other){
                v.push_back(w);
                v.push_back(byWhite[w]);
            }
        }
        auto [it,newRow]=unique.emplace(v,int(rows.size()));
        if(newRow)rows.push_back(std::move(v));
        return ptr[t.get()]=it->second;
    }
    void write(ostream& out)const {
        out<<'[';
        for(size_t i=0;i<rows.size();++i){
            out<<(i?",[":"[");
            for(size_t j=0;j<rows[i].size();++j)out<<(j?",":"")<<rows[i][j];
            out<<']';
        }
        out<<']';
    }
};
}
extern "C" const char* solve75(const uint8_t* moves,int n,int bound,uint64_t budget,int lock) {
    if(n<2 || n>34 || n%2 || bound<1 || bound>19 || lock< -1 || lock>=N)return nullptr;
    Board b;board_init(&b);
    for(int j=0;j<n;++j) {
        int p=moves[j];
        if(p>=N || (j%2==0 && !allowed(b,p)) || !board_play(&b,p) || b.reason)return nullptr;
    }
    auto start=chrono::steady_clock::now();
    try {
        Context ctx(budget);ctx.locked=lock;
        Tree result;bool stopped=false;
        try{result=attack(ctx,b,min(bound,35-n),lock);}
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
           <<",\"replayed\":"<<ctx.replayed<<",\"cutoff\":"<<(stopped?"true":"false")
           <<",\"us\":"<<us<<"}}";
        output=out.str();
        return output.c_str();
    } catch(const exception&) {
        return "{\"status\":\"UNKNOWN\",\"stats\":{\"resource_error\":true}}";
    }
}
