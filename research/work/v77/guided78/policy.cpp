// D8-invariant sparse move policy trained on old plans. No pruning or proof claims.
#include "../../v74/tactical74.cpp"
#include <array>
#include <cmath>
#include <vector>
#include <random>
#include <numeric>
namespace {
constexpr int ND=1<<18, W=22, K=24;
using V=std::array<int,W>;
using A=std::array<V,K>;
int code(int id,int x){uint32_t z=(uint32_t(id)*2654435761u)^uint32_t(x);z^=z>>16;z*=2246822519u;return (z^(z>>13))&(ND-1);}
V features(U8* board,const Move74& m){
    int p=pad(m.b);
    V v;
    int shortLines[4]={},foot=0;
    for(int d=0;d<4;d++){
        int left=0,right=0,s=stride(d);
        for(int i=4;i>0;i--){left=left*4+board[p-i*s];right=right*4+board[p+i*s];}
        if(left>right)std::swap(left,right);
        v[d]=code(1,left+256*right);
        int a=left&15,b=right&15;
        int k=std::min(a,b)+16*std::max(a,b);
        v[4+d]=code(2,k);
        shortLines[d]=k;
        int near=(left&3)+4*(right&3);foot+=1<<((near%4==1)+(near/4==1)+3*((near%4==2)+(near/4==2)));
    }
    std::sort(shortLines,shortLines+4);
    int i=8;
    for(int a=0;a<4;a++)for(int b=a+1;b<4;b++)v[i++]=code(3,shortLines[a]+shortLines[b]*256);
    int flags=m.flags;
    int a=std::min(2,int(m.ends))+3*std::min(2,int(m.open3))+9*std::min(2,int(m.prevent)),b=std::min(2,int(m.threes))+3*std::min(4,int(m.pairs));
    v[14]=code(4,a);v[15]=code(5,b);
    v[16]=code(6,a*16+b);v[17]=code(7,flags+32*(m.white>0));
    v[18]=code(8,m.counter+256*a);v[19]=code(9,m.threes*16+m.pairs);v[20]=code(10,foot);
    v[21]=code(11,m.tier*64+m.prevent*4+(m.open3>0)*2+(m.threes>0));
    return v;
}
float eval(const V& v,const float* w){float out=0;for(int code:v)out+=w[code];return out;}
void padboard(const U8* row,U8* board){
    std::fill_n(board,P*P,U8(3));
    for(int i=0;i<225;i++)board[pad(i)]=row[i];
}
}
extern "C" int policy_size(){return ND;}
extern "C" int learn(const U8* input,const U8* labels,int n,int epochs,float* w){
    std::vector<A> feats;
    std::vector<int> targets,order;
    std::vector<float> g2(ND,1);
    for(int j=0;j<n;j++){
        const U8* row=input+225*j;U8 board[P*P];
        Move74 m[K];one74(row,K,m);
        // Never append out-of-support labels as easy negatives.
        int a=0;while(a<K&&m[a].b!=labels[j])++a;
        if(a==K||m[0].tier>=4||(m[0].flags&BLOCKED))continue;
        padboard(row,board);A v;
        for(int i=0;i<K;i++)v[i]=features(board,m[i]);
        order.push_back(targets.size());targets.push_back(a);feats.push_back(v);
    }
    std::mt19937 rng(78);
    for(int epoch=0;epoch<epochs;epoch++){
        std::shuffle(order.begin(),order.end(),rng);
        for(int j:order){
            const auto& x=feats[j];float p[K],sum=0,top=-1e8;
            for(int a=0;a<K;a++)top=std::max(top,p[a]=eval(x[a],w));
            for(float& u:p)sum+=(u=std::exp(u-top));
            for(int a=0;a<K;a++){
                float grad=(a==targets[j])-p[a]/sum;
                if(std::abs(grad)<0.0001f)continue;
                for(int k:x[a]){g2[k]+=grad*grad;w[k]+=(0.064f*grad-0.000012f*w[k])/std::sqrt(g2[k]);}
            }
        }
    }
    return int(order.size());
}
extern "C" void rank_policy(const U8* row,const float* w,float* out){
    U8 board[P*P];padboard(row,board);
    Move74 m[N];one74(row,N,m);
    std::fill_n(out,N,-10000.f);
    for(auto& entry:m)if(entry.b<N)out[entry.b]=eval(features(board,entry),w);
}
