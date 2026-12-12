// Test whole, fixed opening strategies in source coordinates on actual substituted boards.
#include "density79.cpp"
struct Trial79 {
 Distribution& d;int w,x;std::unordered_map<Key,int,Hash> solved;
 int solve(Key k,int ply) {
    auto m=solved.find(k);if(m!=solved.end())return m->second;
    int r=take(k,ply);solved.emplace(k,r);return r;
 }
 int take(Key k,int ply){
    Key src=k;
    if(!(k.W&g.cell[w]))src.W=(k.W&~g.cell[x])|g.cell[w];
    auto it=d.id.find(src);if(it==d.id.end())return -1;
    auto nr=&d.flat[d.node[it->second].offset];M B=k.B,W=k.W;
    if(*nr>0){
       Replay r;auto a=nr+1;
       for(int i=0;i<*nr;i++)a+=1+*a;
       if(!r.load(nr+1,a-nr-1))return -2;
       if(!r.check(B,W,{},*nr-1))return -3;
       for(auto s:r.seen)if(!s)return -3;
       int h=r.rows.back().p[1];
       return h+ply<=35?h:-4;
    }
    int b=-*nr-1;M dep;
    if((g.cell[b]&(B|W))||!(g.area[b]&(B|W)))return -5;
    int result=judge(B,W,b,dep);if(result==FIVE)return 1;
    if(result!=OK||ply+3>35)return -6;
    M T=B|g.cell[b];
    if(threatened(T,W,{}))return -7;
    M ends=wins(T,W);int high=1;
    M rest=g.all&~(T|W);
    auto step=[&](int y){
       M q=g.cell[y];rest=rest&~q;
       if(ends&~q)return 1;
       int h=solve({T,W|q},ply+2);
       if(h>high)high=h;
       return h;
    };
    if(rest&g.cell[w]){int n=step(w);if(n<0)return n;}
    while(rest){int n=step(rest.first());if(n<0)return n;}
    return high+2;
 }
};
extern "C" int trial79(Distribution* d,int w,int b,int x,const unsigned char* points,int n,int* result){
 try{
    Trial79 task{*d,w,x,{}};
    for(int j=0;j<n;j++){
        int z=points[j];if(z==x)z=w;
        result[j]=task.solve({g.cell[112]|g.cell[b],g.cell[x]|g.cell[z]},4);
    }
    return 1;
 }catch(...){return 0;}
}
