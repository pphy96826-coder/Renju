// Ordered *hints*. No rule adjudication, no side effects on a proof graph.
// Each block handles a board. Each thread evaluates one possible Black move.
#include <algorithm>
#include <cstdint>
#include <new>
#ifdef __CUDACC__
#include <cuda_runtime.h>
#define INLINE74 __device__ __forceinline__
#define UNROLL74 _Pragma("unroll")
#else
#define INLINE74 inline
#define UNROLL74
#endif
using U8 = std::uint8_t;
struct Move74 {
    int32_t score;
    U8 b, tier, ends, block;
    U8 counter, white, fours, open3;
    U8 threes, pairs, prevent, flags;
};
static_assert(sizeof(Move74)==16, "unexpected ABI");
constexpr int N=225, SIDE=15, P=25, NONE=255;
constexpr int LONG=1, D4=2, MAYBE_D3=4, BLOCKED=8, WON=16;
INLINE74 int pad(int b) {return (b/SIDE+5)*P+b%SIDE+5;}
INLINE74 int stride(int d) {return d==0 ? 1 : (d==1 ? P : (d==2 ? P+1 : P-1));}
INLINE74 int flat(int d) {return d==0 ? 1 : (d==1 ? 15 : (d==2 ? 16 : 14));}
INLINE74 int count(unsigned a) {
#ifdef __CUDACC__
    return __popc(a);
#else
    return __builtin_popcount(a);
#endif
}
INLINE74 int low(unsigned a) {
#ifdef __CUDACC__
    return __ffs(a)-1;
#else
    return __builtin_ctz(a);
#endif
}
INLINE74 void masks(const U8* board, int pos, int step, unsigned &b, unsigned &w) {
    // Virtual outside-board cells have both bits set. A wall blocks either
    // color but is never counted as an exterior Black stone.
    b=w=0;
    UNROLL74
    for (int i=0;i<11;++i) {
        unsigned v=board[pos+(i-5)*step];
        b|=(v&1)<<i;
        w|=(v>>1)<<i;
    }
}
INLINE74 Move74 inspect(const U8* board, int b) {
    Move74 m{};
    m.b=U8(b); m.block=m.counter=NONE;
    int flags=0, ends=0, fours=0, open3=0, threes=0, pairs=0, prevent=0;
    UNROLL74
    for(int d=0;d<4;++d) {
        unsigned B,W;
        masks(board,pad(b),stride(d),B,W);
        const unsigned black=B|32u, white=W|32u;
        const unsigned real=black & ~W;
        unsigned after=0, defence=0, prev=0;
        bool open=false;
        UNROLL74
        for(int i=1;i<=5;++i) {
            const unsigned win=31u<<i;
            if (!(W&win)) {
                int n=count(black&win);
                const unsigned ext=real&(65u<<(i-1));  // one cell on either side
                if(n==5) flags|= ext ? LONG : WON;
                if(!ext) {
                    if(n==4) {
                        const unsigned group=black&win;
                        // An open four gives two endpoints for one group.
                        fours+=group!=prev; prev=group;
                        after|=win&~black;
                    }
                    threes+=(n==3);
                    pairs+=(n==2);
                }
            }
            if (!(B&win)) {
                const int n=count(white&win);
                if (n==5) flags|=BLOCKED;
                if (n==4) defence|=win&~white;
            }
        }
        // Potential extensions to an open four. Renju extension legality
        // (including recursive double-threes) stays with the exact solver.
        UNROLL74
        for(int i=2;i<=5;++i) {
            const unsigned body=15u<<i;
            if (!(W&body) && count(black&body)==3
                && !((black|W)&(33u<<(i-1))) && !(real&(129u<<(i-2)))) open=true;
        }
        open3+=open;
        ends+=count(after);
        if (after) m.block=U8(b+(low(after)-5)*flat(d));
        prevent+=count(defence);
    }
    if (ends!=1) m.block=NONE;
    if (fours>=2) flags|=D4;
    if (open3>=2) flags|=MAYBE_D3;
    m.flags=U8(flags); m.ends=U8(ends); m.prevent=U8(prevent); m.fours=U8(fours);
    m.open3=U8(open3); m.threes=U8(threes); m.pairs=U8(pairs);
    return m;
}
// Count all White immediate wins after forced White block t, including old
// ones away from the blocking point. Newly created wins must pass through t.
INLINE74 int counter(const U8* board, const U8* old, int remaining, int b, int t) {
    int n=remaining-old[t];
    for(int d=0;d<4;++d) {
        unsigned B,W;
        masks(board,pad(t),stride(d),B,W);
        W|=32;
        unsigned ends=0;
        UNROLL74
        for(int i=1;i<=5;++i) {
            const unsigned win=31u<<i;
            if(!(B&win) && count(W&win)==4) ends|=win&~W;
        }
        // Before b this point was empty. White cannot claim it as an endpoint.
        while(ends) {
            int a=t+(low(ends)-5)*flat(d);
            n+=a!=b && !old[a];
            ends&=ends-1;
        }
    }
    return n;
}
INLINE74 void finish(const U8* board, const U8* old, int nw, Move74& m) {
    const int b=m.b;
    m.white=U8(nw-old[b]);
    if (m.ends==1) m.counter=U8(counter(board,old,m.white,b,m.block));
    // Exact-five priority follows the project's rule. Other flags are advisory.
    m.tier=(m.flags&WON) ? 5 :
           (m.white || (m.flags&(LONG|D4|MAYBE_D3))) ? 0 :
           (m.ends>=2) ? 4 : m.ends ? 3 :
           (old[b] || m.open3 || m.prevent>=2 || m.threes>=2) ? 2 : 1;
    const int danger=m.counter==NONE ? 0 : (m.counter>=2 ? 2 : m.counter);
    // Distinct tiers dominate. Within a tier favor 4+3, tempo, defence,
    // then viable windows. An unanswered White threat demotes to tier 0.
    m.score=m.tier*1048576+300000 + 90000*old[b]+27000*m.open3+2800*m.threes+
            480*m.pairs+3600*m.prevent-64000*danger-24000*(m.white!=0)
            -16000*((m.flags&MAYBE_D3)!=0)-30000*((m.flags&(LONG|D4))!=0);
}
INLINE74 unsigned key(const Move74& m) {
    return unsigned(m.score)*256u+225u-m.b;  // stable order by lower b on a tie
}
#ifdef __CUDACC__
__global__ void kernel74(const U8* inputs,int k,Move74* output) {
    const int i=threadIdx.x;
    const U8* src=inputs+blockIdx.x*N;
    __shared__ U8 board[P*P],old[256];
    __shared__ unsigned keys[256];
    __shared__ Move74 moves[256];
    for (int p=i;p<P*P;p+=256) {
        int x=p%P-5,y=p/P-5;
        board[p]=(unsigned(x)<SIDE && unsigned(y)<SIDE) ? src[15*y+x] : 3;
    }
    __syncthreads();
    bool free=i<N && !board[pad(i)];
    Move74 m{};
    if(free) m=inspect(board,i);
    old[i]=U8((m.flags&BLOCKED)!=0);
    const int nw=__syncthreads_count(old[i]!=0);
    if(free) finish(board,old,nw,m);
    moves[i]=m;
    keys[i]=free ? key(m) : 0;
    __syncthreads();
    // Bitonic sort 256 integer keys. One writer per pair and stage.
    for(int width=2;width<=256;width*=2) {
        for(int gap=width/2;gap;gap/=2) {
            const int j=i^gap;
            if(i<j) {
                unsigned a=keys[i],b=keys[j];
                if((i&width) ? a>b : a<b) {keys[i]=b; keys[j]=a;}
            }
            __syncthreads();
        }
    }
    if(i<k) {
        unsigned v=keys[i];
        Move74 r{};
        if (v) r=moves[225-(v&255u)]; else r.b=NONE;
        output[blockIdx.x*k+i]=r;
    }
}
struct Context74 {
    U8* in=nullptr;
    Move74* out=nullptr;
    size_t ni=0,no=0;
    cudaStream_t stream=nullptr;
    ~Context74() {
        if (stream) cudaStreamDestroy(stream);
        if (in) cudaFree(in);
        if (out) cudaFree(out);
    }
};
#define CUDA74(call) do { cudaError_t e=(call); if(e!=cudaSuccess) return cudaGetErrorString(e); } while(0)
template <typename T>
static const char* grow(T*& p,size_t& cap,size_t want) {
    if (cap>=want) return nullptr;
    if (p) {CUDA74(cudaFree(p)); p=nullptr; cap=0;}
    CUDA74(cudaMalloc(reinterpret_cast<void**>(&p),sizeof(T)*want));
    cap=want;
    return nullptr;
}
#else
struct Context74 {};
static void one74(const U8* input,int k,Move74* output) {
    U8 board[P*P],old[N];
    std::fill_n(board,P*P,3);
    for (int b=0;b<N;++b) board[pad(b)]=input[b];
    Move74 m[N];
    int n=0,nw=0;
    for (int b=0;b<N;++b) {
        old[b]=0;
        if (input[b]) continue;
        m[n]=inspect(board,b);
        old[b]=U8((m[n].flags&BLOCKED)!=0);
        nw+=old[b];
        ++n;
    }
    for(int i=0;i<n;++i) finish(board,old,nw,m[i]);
    int used=std::min(k,n);
    std::partial_sort(m,m+used,m+n,[](const Move74& a,const Move74& b){return key(a)>key(b);});
    std::copy_n(m,used,output);
    for(int i=used;i<k;++i) {output[i]=Move74{};output[i].b=NONE;}
}
#endif
extern "C" Context74* new74() {return new(std::nothrow) Context74();}
extern "C" void delete74(Context74* c) {delete c;}
extern "C" const char* rank74(Context74* c,const U8* in,int n,int k,Move74* out) {
    if (!c || !in || !out || k<=0 || k>N || n<1 || n>65536) return "invalid arguments";
#ifdef __CUDACC__
    if(!c->stream) CUDA74(cudaStreamCreateWithFlags(&c->stream,cudaStreamNonBlocking));
    size_t ni=size_t(n)*N,no=size_t(n)*k;
    if (const char* err=grow(c->in,c->ni,ni)) return err;
    if (const char* err=grow(c->out,c->no,no)) return err;
    CUDA74(cudaMemcpyAsync(c->in,in,ni,cudaMemcpyHostToDevice,c->stream));
    kernel74<<<n,256,0,c->stream>>>(c->in,k,c->out);
    CUDA74(cudaGetLastError());
    CUDA74(cudaMemcpyAsync(out,c->out,sizeof(Move74)*no,cudaMemcpyDeviceToHost,c->stream));
    CUDA74(cudaStreamSynchronize(c->stream));
#else
    for(int i=0;i<n;++i) one74(in+i*N,k,out+i*k);
#endif
    return nullptr;
}
