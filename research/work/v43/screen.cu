#include <cuda_runtime.h>
#include <chrono>
#include <fstream>
#include <vector>
#include <cstdio>
#include <algorithm>
#include <cstdlib>
using namespace std;
#define TRY(X) do { auto err=(X); if(err!=cudaSuccess){fprintf(stderr,"%s\n",cudaGetErrorString(err)); return 2;} }while(0)
__host__ __device__ int evaluate(const unsigned char *p,int cell){
 if(p[cell]) return -1;
 int m=cell%15,n=cell/15;
 int score=0;
 for(int d=0;d<4;d++){
  int dx=d==1?0:1,dy=d==0?0:(d==3?-1:1);
  for(int j=0;j<5;j++){
   int u=m-j*dx,v=n-j*dy;
   if(u<0 || u+4*dx>14 || v<0 || v>14 || v+4*dy<0 || v+4*dy>14)continue;
   int b=0,w=0;
   for(int k=0;k<5;k++){int c=p[(v+k*dy)*15+u+k*dx];b+=(c==1);w+=(c==2);}
   if(!w)score+=b==4?100000:b==3?1800:b==2?60:b==1?4:0;
   if(!b)score+=w==4?50000:w==3?480:w==2?16:0;
  }
 }
 return score;
}
__global__ void screen(const unsigned char* p,int* result,int n){
 int i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i<n)result[i]=evaluate(p+(i/225)*225,i%225);
}
int main(int argc,char**argv){
 if(argc!=4)return 1;
 ifstream ss(argv[1],ios::ate|ios::binary);
 int len=int(ss.tellg());if(len<=0||len%225||len>225*24000)return 1;
 vector<unsigned char> p(len);ss.seekg(0);ss.read((char*)p.data(),len);if(!ss)return 1;
 vector<int> ref(len),res(len);auto now=[](){return chrono::steady_clock::now();};
 auto elapsed=[&](auto begin){return chrono::duration<double,milli>(now()-begin).count();};
 auto start=now();
 for(int i=0;i<len;i++)ref[i]=evaluate(p.data()+(i/225)*225,i%225);
 double cpu=elapsed(start);
 ofstream out(argv[2],ios::binary);
 double cold=0,warm=0;
 if(atoi(argv[3])){
  unsigned char *a;int *b;
  start=now();TRY(cudaSetDevice(0));TRY(cudaMalloc(&a,len));TRY(cudaMalloc(&b,4*len));
  vector<double> ts;
  for(int t=0;t<=6;t++){
   auto run=now();
   TRY(cudaMemcpy(a,p.data(),len,cudaMemcpyHostToDevice));
   screen<<<(len+255)/256,256>>>(a,b,len);TRY(cudaGetLastError());
   TRY(cudaMemcpy(res.data(),b,4*len,cudaMemcpyDeviceToHost));
   if(!t)cold=elapsed(start);else ts.push_back(elapsed(run));
   if(res!=ref)return 3;
  }
  sort(ts.begin(),ts.end());warm=(ts[2]+ts[3])/2;
  TRY(cudaFree(a));TRY(cudaFree(b));
 }
 out.write((char*)(warm>0?res.data():ref.data()),4*len);if(!out)return 4;
 printf("{\"cells\":%d,\"cpu_ms\":%.4f,\"cold_ms\":%.4f,\"warm_ms\":%.4f}\n",len,cpu,cold,warm);
}
