// SPDX-License-Identifier: GPL-3.0-only
// Check a strategy by replaying actual moves. Ignore every supplied distance.
// Inputs are fixed finite files; no engine, network, hint, or learned rule.
#include <atomic>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#define COUNT_ENDINGS
#include "transfer33.cpp"

namespace {
using std::string;
void require(bool ok,const string &why){
    if(!ok)throw std::runtime_error(why);
}
string coordinate(int p){return string(1,char('A'+p%15))+std::to_string(15-p/15);}
struct Start{
    uint8_t stones[4];
    int index,mult;
    string name()const{
        string s;
        for(int x:stones){if(!s.empty())s+=' ';s+=coordinate(x);}
        return s;
    }
};
void readBook(Data& table,const string& file){
    std::ifstream in(file,std::ios::binary);
    require(bool(in),"cannot open book");
    auto byte=[&](){
        int x=in.get();require(x>=0,"truncated book");return x;
    };
    auto id=[&](){
        uint32_t i=0;
        for(int k=0;k<4;k++)i|=uint32_t(byte())<<(k*8);
        require(i<table.r.size(),"non-backward reference");
        return int(i);
    };
    require(byte()==255,"missing implicit finish");byte();
    require(byte()==0&&id()==0,"invalid implicit finish");
    while(in.peek()!=std::char_traits<char>::eof()){
        int b=byte();byte();
        int n=byte(),base=id();
        require(b<N&&n<=N,"bad record");
        std::vector<int> e;
        int last=-1;
        for(int k=0;k<n;k++){
            int w=byte(),j=id();
            require(w<N&&w>last,"unordered or duplicate exception");
            last=w;e.push_back(w);e.push_back(j);
        }
        require(reuse_add(&table,b,base,e.data(),n)>0,"invalid action");
    }
    require(in.eof()&&table.r.size()>1,"empty or damaged book");
}
std::vector<Start> readStarts(const Data& table,const string& path){
    std::ifstream in(path);
    require(bool(in),"cannot open opening table");
    auto value=[&](int n){
        int x;require(bool(in>>x)&&x>=0&&x<n,"invalid opening field");return x;
    };
    std::vector<Start> roots;
    int physical=0;
    bool seen[8][8]{};
    for(int i=0;i<35;i++){
        int w=value(N),b=value(N),m=value(9);
        int x=std::abs(w%15-7),y=std::abs(w/15-7);
        if(x>y)std::swap(x,y);
        require(w!=112&&b!=112&&b!=w&&!seen[x][y],"duplicate or occupied opening");
        require(m==((x==0||x==y)?4:8),"bad symmetry count");
        seen[x][y]=true;
        for(int z=0;z<N;z++){
            int k=value(int(table.r.size()));
            if(z==w||z==b||z==112){
                require(!k,"occupied White 4");continue;
            }
            require(k!=0,"missing White 4");
            roots.push_back({{112,uint8_t(w),uint8_t(b),uint8_t(z)},k,m});
            physical+=m;
        }
    }
    in>>std::ws;require(in.eof(),"unexpected opening record");
    require(physical==49728&&roots.size()==7770,"missing physical start");
    return roots;
}
using Counts=std::array<uint64_t,36>;
bool proves(const Data& table,const Start& q,int end,Counts& hist){
    Work state(table,0);
    if(!state.init(q.stones,4))return false;
    Set x;x.set(N);
    state.end=end;
    if(state.visit(q.index,end-4,x)!=x || state.overflow)return false;
    hist=state.outcomes;
    return true;
}
}

int main(int argc,char** argv){
    try{
        require(argc>=2 && argc<=4,"usage: bounds33 directory [threads [cap]]");
        int workers=argc>=3?std::stoi(argv[2]):2;
        int cap=argc>=4?std::stoi(argv[3]):35;
        require(workers>=1&&workers<=128,"invalid thread count");
        require(cap==31||cap==33||cap==35,"expected 31, 33 or 35");
        string prefix=string(argv[1])+"/";
        Data table;readBook(table,prefix+"policy.raw");
        auto roots=readStarts(table,prefix+"start.txt");
        std::vector<uint8_t> results(roots.size(),0);
        std::vector<Counts> hist(roots.size());
        std::atomic<size_t> issued{0};
        std::vector<std::thread> threads;
        for(int w=0;w<workers;w++)threads.emplace_back([&]{
            for(size_t i=issued++;i<roots.size();i=issued++){
                int target=std::min(cap,33);
                if(proves(table,roots[i],target,hist[i]))results[i]=uint8_t(target);
                else if(cap==35&&proves(table,roots[i],35,hist[i]))results[i]=35;
            }
        });
        for(auto& t:threads)t.join();
        int later=0,physical=0,missing=0;
        Counts distribution{};
        uint64_t total=0;
        for(size_t i=0;i<roots.size();i++){
            if(results[i])for(int ply=1;ply<=cap;ply+=2){
                require(hist[i][ply]<=(UINT64_MAX-total)/roots[i].mult,"terminal count overflow");
                uint64_t n=hist[i][ply]*roots[i].mult;
                distribution[ply]+=n;total+=n;
            }
            if(!results[i]){
                if(missing++<12)std::cerr<<"REJECT "<<roots[i].name()<<'\n';
            }else if(results[i]>33){
                std::cout<<"LONG "<<roots[i].name()<<" "<<roots[i].mult<<'\n';
                later++;physical+=roots[i].mult;
            }
        }
        require(!missing,"strategy fails on "+std::to_string(missing)+" representative starts");
        for(int ply=1;ply<=cap;ply+=2)if(distribution[ply])
            std::cout<<"Ply "<<ply<<" finished "<<distribution[ply]<<"\n";
        std::cout<<"Terminal histories "<<total<<"\n";
        std::cout<<"PASS 35 orbits, 7770 representative and 49728 physical starts, upper bound "
                 <<(later?35:std::min(cap,33))<<"\n";
        std::cout<<"Starts exceeding 33 in this strategy: "<<later<<" representative, "
                 <<physical<<" physical\n";
        return 0;
    }catch(const std::exception& e){
        std::cerr<<"FAIL "<<e.what()<<"\n";
        return 1;
    }
}
