// Candidate generator only. Every selected strategy goes back through course-proof.
#include "course_body.hpp"
#include <map>
#include <algorithm>

static bool promising(Position p,const Cells& line,int ply){
    if(line.empty())return false;
    for(int i=0;i<(int)line.size();i++){
        const int b=line[i];
        if(++ply>35||b<0||b>=225||p.other.stones[b]||!legal(p.grid,p.history,as_loc(b),P_BLACK))return false;
        int end=p.play(b,P_BLACK);
        if(end)return end==1 && i+1==(int)line.size();
        if(ply+2>35)return false;
        uint8_t w[225],a[225];
        offline::winning_points(p.other.stones,offline::WHITE,w);
        if(std::any_of(w,w+225,[](uint8_t x){return x!=0;}))return false;
        offline::winning_points(p.other.stones,offline::BLACK,a);
        int count=0,forced=-1;
        for(int t=0;t<225;t++)if(a[t]&&wins(p.grid,p.history,as_loc(t),P_BLACK)){
            forced=t;count++;
        }
        if(count==0)return false;
        if(count>=2)return i+1==(int)line.size();
        if(p.play(forced,P_WHITE))return false;
        ++ply;
    }
    return false;
}
static Cells hint(const Position& child){
    const auto pv=CourseTactics::findWin(child.grid,P_BLACK,5000);
    Cells line;
    for(int i=0;i<pv.length;i++)
        line.push_back(Location::getY(pv.attacks[i],15)*15+Location::getX(pv.attacks[i],15));
    return line;
}
static json block(const json& req){
    auto path=req.at("path").get<Cells>();
    check(path.size()%2==1 && path.size()<35,"odd prefix");
    Position p;
    for(int m:path)check(m>=0&&m<225&&p.play(m,p.history.presumedNextMovePla)==0,"bad prefix");
    auto pool=req.at("lines").get<std::vector<Cells>>();
    bool compare=req.value("compare",false);
    Cells legal_points;
    for(int w=0;w<225;w++)if(!p.other.stones[w])legal_points.push_back(w);
    auto solve=[&](int w,bool allow_hint){
        Position child=p;
        if(child.play(w,P_WHITE)!=0)return -2;
        int i=0;
        for(const auto& line:pool){
            bool hit=promising(child,line,path.size()+1);
            if(compare)check(hit==valid_leaf(child,line) || path.size()+2*line.size()+2>35,"candidate disagreement");
            if(hit)return i;
            ++i;
        }
        if(allow_hint){
            Cells t=hint(child);
            if(promising(child,t,path.size()+1)){
                pool.push_back(t);
                for(int k=int(t.size())-1;k>0;k--)pool.emplace_back(t.begin(),t.begin()+k);
                return i;
            }
        }
        return -1;
    };
    std::vector<Cells> hits;
    Cells holes;
    int budget=req.value("budget",3);
    for(int w:legal_points){
        int i=solve(w,false);
        if(i==-2)return json{{"counter",w}};
        if(i<0 && budget>0){budget--;i=solve(w,true);}
        if(i<0)holes.push_back(w);
        else hits.push_back({w,i});
    }
    if(!holes.empty()&&holes.size()<=size_t(req.value("rescue",18))){
        Cells left;
        for(int w:holes){
            int i=solve(w,true);
            if(i<0)left.push_back(w);
            else hits.push_back({w,i});
        }
        holes.swap(left);
    }
    return json{{"lines",pool},{"hits",hits},{"missing",holes}};
}
int main(){
    Board::initHash();
    std::ios::sync_with_stdio(false);
    std::string row;
    while(std::getline(std::cin,row)){
        try{auto r=block(json::parse(row));std::cout<<r.dump()<<std::endl;}
        catch(const std::exception& e){std::cout<<json{{"error",e.what()}}.dump()<<std::endl;}
    }
}
