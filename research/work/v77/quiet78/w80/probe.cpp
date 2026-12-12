// A virtual guide classifies physical replies. Only actual checked children
// are eligible for exporting into upper search.
#include "../quiet.cpp"
extern "C" const char* probe(const uint8_t* p,int n,int d,int budget,int perChild,int prep) {
    if(n<5||n%2==0||n>31||d<5||d>29||budget<=0||perChild<=0||prep<0||prep>2)return nullptr;
    Board v;board_init(&v);
    for(int i=0;i<n;i++)if(p[i]>=N||(!(i%2)&&!allowed(v,p[i]))||!board_play(&v,p[i])||v.reason)return nullptr;
    if(!wins(v,BLACK).empty()||!wins(v,WHITE).empty())return nullptr;
    Board pass=v;playW(pass,PASS);
    Windows post(v);Quiet c(100000000,9,1,0);
    c.deadline=budget;
    d=min(d,34-n);
    Answer guide;
    try{
        for(int h=9;h<d;h+=4)if((guide=c.go(pass,post,h,-1,0,6,18000,1)))break;
        if(!guide)guide=c.go(pass,post,d,-1,0,7,30000,1);
        if(!guide&&prep>0)guide=c.go(pass,post,d,-1,1,6,50000,1);
    }catch(const Quiet::Stop&){}
    if(!guide)return nullptr;
    Sensitive m;m.scan(v,post,guide.t);
    int s[N]={};List hard;
    for(int w=0;w<N;w++)if(!v.stones[w]&&m.bad[w]){
        s[w]=w==guide.t->b?3000:0;
        for(int id:T.touch[w]){
            int code=post.count[id];s[w]+=code==-24?2200:code==3?1100:code==-16?30:code==2?25:0;
        }
        hard.push_back(w);
    }
    sort(hard.begin(),hard.end(),[&](int a,int b){return s[a]!=s[b]?s[a]>s[b]:a<b;});
    ostringstream out;
    {Export e;e.emit(guide.t);out<<"{\"guide\":";e.write(out);}
    out<<",\"cost\":"<<guide.cost<<",\"exceptions\":[";
    int misses=0,good=0;
    for(size_t i=0;i<hard.size();i++){
        int w=hard[i];
        out<<(i?",[":"[")<<w<<",";
        Board a=v;
        Answer x;
        if(playW(a,w)&&misses<14){
            Windows child=post;child.move(w,WHITE);
            int counter=Quiet::counter(a);
            c.deadline=c.ticks+perChild;
            try{
                if(d>=17)x=c.go(a,child,13,counter,0,4,200000,1);
                if(!x)x=c.go(a,child,d,counter,0,7,300000,1);
                if(!x&&prep==2)x=c.go(a,child,d,counter,1,6,300000,1);
            }catch(const Quiet::Stop&){}
        }
        if(!x){++misses;out<<"null";}
        else{++good;Export e;e.emit(x.t);e.write(out);}
        out<<"]";
    }
    out<<"],\"ticks\":"<<c.ticks<<",\"good\":"<<good<<",\"misses\":"<<misses<<"}";
    output=out.str();return output.c_str();
}
