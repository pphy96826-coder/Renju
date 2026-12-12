// Analyze already checked strategy volumes. No virtual pass contributes to the histogram.
#include "fastverify78/replay.cpp"
#include <stdexcept>
#include <cstdio>
#include <string>
namespace {
using U=unsigned __int128;
void demand(bool ok){if(!ok)throw std::runtime_error("invalid expansion");}
struct Node79 {Key k; int offset;U weight;};
struct Distribution {
 std::unordered_map<Key,int,Hash> id;
 std::vector<Node79> node;std::vector<int> flat;std::vector<int> level[36];
 U black[225]{},defense[225]{},finish[225]{},late[36]{},freeW=0,edges=0;
 void insert(Key k,int ply,int off){
   if(!id.emplace(k,int(node.size())).second)return;
   level[ply].push_back(node.size());node.push_back({k,off,0});
 }
 void push(Key k,U n){auto i=id.find(k);demand(i!=id.end());node[i->second].weight+=n;}
 void terminate(int b,int p,U n){finish[b]+=n;late[p]+=n;}
 void tactic(M B,M W,int p,const int*const* rows,int i,U n){
   auto r=rows[i];int b=r[0],f=r[2];M T=B|g.cell[b];
   demand(!(g.cell[b]&(B|W))&&p<=35);
   if(f==-2){terminate(b,p,n);return;}
   black[b]+=n;edges+=(225-p)*n;
   int nb=225-p;
   if(f==-1){
      M ends=wins(T,W);int b1=ends.first();demand(b1<225);
      int b2=(ends&~g.cell[b1]).first();demand(b2<225);
      terminate(b1,p+2,n*(nb-1));terminate(b2,p+2,n);return;
   }
   if(f>=0){
      defense[f]+=n;terminate(f,p+2,n*(nb-1));
      tactic(T,W|g.cell[f],p+2,rows,r[3],n);return;
   }
   demand(f==-3);
   M rest=g.all&~(T|W);
   for(int j=4;j<r[-1];j+=2){
      int w=r[j];demand(bool(rest&g.cell[w]));defense[w]+=n;
      tactic(T,W|g.cell[w],p+2,rows,r[j+1],n);rest=rest&~g.cell[w];
   }
   freeW+=rest.count()*n;
   while(rest){int w=rest.first();rest=rest&~g.cell[w];tactic(T,W|g.cell[w],p+2,rows,r[3],n);}
 }
 void visit(Node79& v,int ply){
   U n=v.weight;if(!n)return;v.weight=0;
   M B=v.k.B,W=v.k.W;int p=ply+1;const int* data=&flat[v.offset];int nr=*data++;
   if(nr<0){
     int b=-nr-1;M T=B|g.cell[b];demand(!(g.cell[b]&(B|W)));
     if(wins(B,W)&g.cell[b]){terminate(b,p,n);return;}
     black[b]+=n;edges+=(225-p)*n;M ends=wins(T,W);
     for(M rest=g.all&~(T|W);rest;){
       int w=rest.first();rest=rest&~g.cell[w];M left=ends&~g.cell[w];
       if(left){terminate(left.first(),p+2,n);continue;}
       if(ends)defense[w]+=n;else freeW+=n;
       push({T,W|g.cell[w]},n);
     }
   }else{
     thread_local std::vector<const int*> rows;
     rows.clear();
     for(int j=0;j<nr;j++){rows.push_back(data+1);data+=1+*data;}
     tactic(B,W,p,rows.data(),nr-1,n);
   }
 }
};
std::string fmt(U v){std::string s;do{s.push_back(char('0'+v%10));v/=10;}while(v);std::reverse(s.begin(),s.end());return s;}
}
extern "C" void* create79(){return new Distribution();}
extern "C" void release79(Distribution *d){delete d;}
extern "C" int load79(Distribution *d,const int* s,int n){
  try{
    int j=0;
    while(j<n){
      int p=s[j++];Key k{};demand(p>=4&&p<=34&&p+j<n);
      for(int a=0;a<p;a++){int x=s[j++];demand((unsigned)x<225);(a%2?k.W:k.B)|=g.cell[x];}
      int size=s[j++];demand(size>0&&j+size<=n);
      d->insert(k,p,d->flat.size());d->flat.insert(d->flat.end(),s+j,s+j+size);j+=size;
    }
    return 1;
  }catch(...){return 0;}
}
extern "C" const char* calc79(Distribution* d,const unsigned char* q,int m){
 try{
   for(auto& x:d->black)x=0;
   for(auto& x:d->defense)x=0;
   for(auto& x:d->finish)x=0;
   for(auto& x:d->late)x=0;
   d->freeW=0;d->edges=0;
   for(int i=0;i<m;i++,q+=4)d->push({g.cell[q[0]]|g.cell[q[2]],g.cell[q[1]]|g.cell[q[3]]},1);
   for(int p=4;p<=34;p+=2)for(int i:d->level[p])d->visit(d->node[i],p);
   static thread_local std::string z;z.clear();
   for(auto x:d->black)z+=fmt(x)+" ";
   for(auto x:d->defense)z+=fmt(x)+" ";
   for(auto x:d->finish)z+=fmt(x)+" ";
   for(auto x:d->late)z+=fmt(x)+" ";
   z+=fmt(d->freeW)+" "+fmt(d->edges);return z.c_str();
 }catch(...){return nullptr;}
}
