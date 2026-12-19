// SPDX-License-Identifier: GPL-3.0-only
// A displaced reflection is only a policy proposal. Neither proof tags nor
// conclusions are transferred. Full board coordinates are never wrapped.
#pragma once
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <vector>
namespace offset_policy {
using word=std::uint64_t;
constexpr int reflect(int p){
    return p<0 || p>=210 || p%15==0 ? -1 : (p%15-1)*15 + p/15+1;
}
inline word key(const word* b,const word* e,int k,int r){
    word v=word(131*k+r);
    for(int i=0;i<4;i++){
        v=(v^b[i])*0x9e3779b97f4a7c15ULL;
        v^=v>>31;
        v=(v+e[i])*0xe7037ed1a0b428dbULL;
        v^=v>>27;
    }
    return v*0x94d049bb133111ebULL;
}
constexpr word magic=0x4833354d49523031ULL;
#ifndef H35_MIRROR_BITS
#define H35_MIRROR_BITS 19
#endif
static_assert(H35_MIRROR_BITS>=8 && H35_MIRROR_BITS<=26,"mirror index size");
constexpr unsigned max_moves=1u<<H35_MIRROR_BITS;
#ifdef H35_MIRROR_EXPORT
struct Writer{
    std::array<int,225> map{};
    std::FILE* fp=nullptr;
    unsigned saved=0,clipped=0,omitted=0;
    struct Record{word id;unsigned char move;};
    std::array<std::vector<Record>,19> levels;
    int low=18,extra_turns=0;
    bool top=false;
    void record(word id,unsigned char mv){
        put(&id,8);put(&mv,1);
    }
    Writer(){
        for(int p=0;p<225;p++)map[p]=reflect(p);
    }
    void open(){
        const char* path=std::getenv("MIRROR_EXPORT");
        if(!path || !(fp=std::fopen(path,"wb")))throw std::runtime_error("mirror output");
        // A local transplant changes ordering only. Require a bijection so
        // the proposal cannot collapse occupied points or create an empty
        // slot by losing a stone. The original board is still replayed.
        const char* projection=std::getenv("MIRROR_PERMUTATION");
        if(projection){
            std::array<unsigned char,225> coords{};
            auto* in=std::fopen(projection,"rb");
            if(!in)throw std::runtime_error("missing coordinate proposal");
            bool ok=std::fread(coords.data(),1,225,in)==225 &&
                    std::fgetc(in)==EOF && !std::ferror(in);
            std::fclose(in);
            std::array<bool,225> used{};
            if(!ok)throw std::runtime_error("invalid proposal length");
            for(unsigned i=0;i<225;i++){
                unsigned v=coords[i];
                if(v>=225 || used[v])throw std::runtime_error("invalid permutation");
                used[v]=true;
                map[i]=int(v);
            }
        }
        // A longer horizon changes only the address used for MOVE hints.
        // The source reader still checks the original depth and all rules.
        if(const char* more=std::getenv("H35_HINT_EXTRA_TURNS")){
            if(!more[0] || more[1] || more[0]<'1' || more[0]>'4')
                throw std::runtime_error("invalid policy extension");
            extra_turns=more[0]-'0';
        }
        put(&magic,8);
        top=std::getenv("MIRROR_TOP")!=nullptr;
    }
    void put(const void* data,size_t n){
        if(std::fwrite(data,1,n,fp)!=n)throw std::runtime_error("mirror write");
    }
    // A local coordinate in a 250-oriented stream maps back to the root
    // through all surrounding orientation wrappers before reflection.
    void orient(int t){
        auto old=map;
        for(int p=0;p<225;p++){
            int x=p%15,y=p/15;
            if(t&4)std::swap(x,y);
            if(t&1)x=14-x;
            if(t&2)y=14-y;
            map[15*y+x]=old[p];
        }
    }
    void offer(const Board&black,const Board&white,int k,int r,int w){
        k+=extra_turns;
        if(k>18)throw std::runtime_error("bad extended policy depth");
        if(k<3)return;
        if(saved==max_moves&&(!top||k<=low)){++omitted;return;}
        bool good=map[w]>=0;
        Board b,e=all;
        black.visit([&](int i){
            if(map[i]<0)good=false;
            else b.insert(map[i]);
        });
        Board a=b;
        white.visit([&](int i){
            if(map[i]<0)good=false;
            else a.insert(map[i]);
        });
        if(!good){++clipped;return;}
        e=e-a;
        word id=key(b.v,e.v,k,r);
        unsigned char mv=static_cast<unsigned char>(map[w]);
        // Store the first (real root) record in place, even when we
        // prioritize the upper levels of a very large strategy.
        if(!top||!saved){record(id,mv);++saved;return;}
        if(k>18)throw std::runtime_error("bad strategy depth");
        levels[k].push_back({id,mv});
        if(saved==max_moves){
            levels[low].pop_back();++omitted;
            while(low<18&&levels[low].empty())++low;
        }else{++saved;low=std::min(low,k);}
    }
    void close(){
        if(top)for(int k=18;k>=3;k--)
            for(const auto&e:levels[k])record(e.id,e.move);
        if(std::fclose(fp))throw std::runtime_error("mirror close");
        fp=nullptr;
        std::cerr<<"MIRROR "<<saved<<" "<<clipped<<" "<<omitted<<"\n";
    }
    ~Writer(){if(fp)std::fclose(fp);}
};
#else
// A hash match only reorders legal empty White moves. Even a hash collision
// cannot return a success or bypass a group, forced response, foul or check.
struct Slot{word id;unsigned char move;};
static std::vector<Slot> table;
static size_t mask=0;
static word hits=0,virtuals=0,queries=0;
static bool active=false,fast=false;
static int extraBlack=-1,extraWhite=-1,extraDepth=0;
static void set_context(){
    extraBlack=extraWhite=-1;extraDepth=0;
    const char* file=std::getenv("MIRROR_EXTRA_PAIR");
    if(!file||!*file)return;
    std::ifstream in(file,std::ios::binary);
    unsigned char opt[3]={0};
    if(!in.read(reinterpret_cast<char*>(opt),3)||in.peek()!=EOF||in.bad()
       ||opt[0]>=225||opt[1]>=225||opt[0]==opt[1]||opt[2]>17)
        throw std::runtime_error("bad policy context");
    extraBlack=opt[0];extraWhite=opt[1];extraDepth=opt[2];
}
static void start(){
    hits=virtuals=queries=0;active=false;set_context();
    fast=std::getenv("MIRROR_FAST")!=nullptr;
    const char*path=std::getenv("MIRROR_POLICY");
    if(!path||!*path)return;
    std::ifstream f(path,std::ios::binary|std::ios::ate);
    auto bytes=static_cast<long long>(f.tellg());
    if(bytes<8 || bytes>8+9*max_moves || (bytes-8)%9)throw std::runtime_error("mirror length");
    word header=0;
    f.seekg(0);f.read(reinterpret_cast<char*>(&header),8);
    if(!f||header!=magic)throw std::runtime_error("mirror header");
    size_t count=(bytes-8)/9,cap=8;
    if(!count)return;
    while(cap<2*count)cap*=2;
    table.assign(cap,Slot{0,255});mask=cap-1;
    for(size_t i=0;i<count;i++){
        word id;unsigned char w;
        f.read(reinterpret_cast<char*>(&id),8);f.read(reinterpret_cast<char*>(&w),1);
        if(!f||w>=225)throw std::runtime_error("mirror entry");
        size_t j=id&mask;
        while(table[j].move!=255&&table[j].id!=id)j=(j+1)&mask;
        table[j]=Slot{id,w};
    }
    active=true;
}
inline int pick(const Pos&a,int k,int rank){
    if(!active||k<3)return -1;
    ++queries;
    // The two stones remain on the real board. These copies are used
    // exclusively for an ordering lookup in an earlier strategy.
    word id;
    if(extraBlack<0)id=key(a.black.u,a.free.u,k,rank);
    else{
        if(!a.black.get(extraBlack)||a.free.get(extraWhite)||a.black.get(extraWhite))
            return -1;
        auto b=a.black,e=a.free;
        b.flip(extraBlack);e.add(extraBlack);e.add(extraWhite);
        id=key(b.u,e.u,k+extraDepth,rank);
    }
    size_t j=id&mask;
    for(;table[j].move!=255;j=(j+1)&mask){
        if(table[j].id!=id)continue;
        int w=table[j].move;
        if(!a.free.get(w))return -1;
        ++hits;if(rank)++virtuals;
        return w;
    }
    return -1;
}
static void report(){
    if(const char*p=std::getenv("MIRROR_REPORT")){
        std::ofstream f(p);
        if(!(f<<queries<<" "<<hits<<" "<<virtuals<<"\n"))throw std::runtime_error("mirror report");
    }
}
#endif
}
