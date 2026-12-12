// Score each physical reply to an unverified Black setup by its best geometric
// continuation. Hints only. Adjudication and frozen-rank choices remain on CPU.
#include "tactical74.cpp"
__global__ void replies(const U8* encoded, int* scores) {
    const int id=blockIdx.x, w=id%N, i=threadIdx.x;
    auto src=encoded+id/N*N;
    if(src[w]) {if(!i) scores[id]=-1; return;}
    __shared__ U8 board[P*P],old[256];
    __shared__ int warp_max[8];
    for(int a=i;a<P*P;a+=256) {
        int x=a%P-5,y=a/P-5,v=15*y+x;
        board[a]=(unsigned(x)<SIDE && unsigned(y)<SIDE)?(v==w?2:src[v]):3;
    }
    __syncthreads();
    bool free=i<N&&!board[pad(i)];
    Move74 m{};
    if(free)m=inspect(board,i);
    old[i]=U8((m.flags&BLOCKED)!=0);
    int num=__syncthreads_count(old[i]!=0);
    if(free)finish(board,old,num,m);
    int s=free?m.score:0;
    for(int d=16;d;d/=2)s=max(s,__shfl_down_sync(0xffffffffu,s,d));
    if(!(i&31))warp_max[i/32]=s;
    __syncthreads();
    if(i<32) {
        s=i<8?warp_max[i]:0;
        for(int d=4;d;d/=2)s=max(s,__shfl_down_sync(0xffffffffu,s,d));
        if(i==0)scores[id]=s;
    }
}
extern "C" const char* scan74(Context74* c,const U8* data,int n,int* dest) {
    if(!c||!dest||!data||n<=0||n>65536)return "scan arguments";
    if(!c->stream) CUDA74(cudaStreamCreateWithFlags(&c->stream,cudaStreamNonBlocking));
    size_t count=size_t(n)*N;
    if(const char* err=grow(c->in,c->ni,count))return err;
    if(const char* err=grow(c->out,c->no,(count+3)/4))return err;
    CUDA74(cudaMemcpyAsync(c->in,data,count,cudaMemcpyHostToDevice,c->stream));
    replies<<<count,256,0,c->stream>>>(c->in,reinterpret_cast<int*>(c->out));
    CUDA74(cudaGetLastError());
    CUDA74(cudaMemcpyAsync(dest,c->out,count*sizeof(int),cudaMemcpyDeviceToHost,c->stream));
    CUDA74(cudaStreamSynchronize(c->stream));
    return nullptr;
}
