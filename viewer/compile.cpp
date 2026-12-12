// Converts an already verified v80 release to an exact labelled strategy DAG.
// No play is sampled. Real cells only; implicit winning endpoint 0 is resolved
// against the actual, oriented board when one of these edges is followed.
#include <iostream>
#include <fstream>
#include <string>
#include <chrono>
#include <zlib.h>
#include <map>
#include <cassert>
#include <utility>
#include <sstream>
#include "../proof/work/v77/fastverify78/replay.cpp"
using namespace std;
void insist(bool ok, const char* where) {if(!ok)throw runtime_error(where);}
using Id=uint32_t;
using Edges=vector<pair<int,Id>>;
void put(string& dst, Id n) {for(int i=0;i<4;i++)dst+=char(n>>(i*8));}
Id get(const string& s,size_t k) {Id n=0;for(int i=0;i<4;i++)n|=Id((unsigned char)s[k+i])<<(i*8);return n;}
int flip(int p){return p%15*15+p/15;}
M flip(M m){M o;for(;m;){int p=m.first();o|=g.cell[flip(p)];m=m&~g.cell[p];}return o;}
int hex1(char c){
    if(c>='0'&&c<='9')return c-'0';
    insist('a'<=c && c<='f',"hex");return 10+c-'a';
}
struct DAG {
    // b, d, exceptionCount, implicitChild, (square, child)*.
    // d is plies from this black move INCLUSIVE. All continuations have the
    // same remaining duration wherever the record is reused.
    unordered_map<string,Id> ids;
    vector<Id> off{0};
    string buf=string(7,0);
    unordered_map<Id,Id> reflected;
    uint64_t rows=0,raw=0,edgeCount=0,upper=0,refs=0,won=0,pinWin=0;
    int largest=0;
    DAG(){buf[0]=char(255);buf[1]=1;ids.reserve(1000000);}
    int depth(Id n)const{return (unsigned char)buf[off[n]+1];}
    Id make(int b,int d,Id def,const Edges& edges){
        insist(b>=0&&b<225&&d>=1&&d<=33&&(d%2)&&edges.size()<=224,"node");
        string t;t.reserve(7+5*edges.size());t+=char(b);t+=char(d);t+=char(edges.size());put(t,def);
        int dm=depth(def),last=-1;
        for(auto [x,k]:edges){
            insist(x>last&&x<225&&k<off.size(),"ordering");last=x;
            dm=max(dm,depth(k));t+=char(x);put(t,k);
        }
        insist(d==1? (def==0&&edges.empty()) : d==dm+2,"duration");
        auto r=ids.emplace(std::move(t),off.size());Id id=r.first->second;
        if(r.second){
            insist(buf.size()<0xffffffffU-2000,"offset overflow");
            off.push_back(Id(buf.size()));buf+=r.first->first;edgeCount+=edges.size();
        }
        return id;
    }
    Id reflect(Id n){
        if(!n)return 0;
        if(auto i=reflected.find(n);i!=reflected.end())return i->second;
        int k=off[n],b=flip((unsigned char)buf[k]),d=depth(n),m=(unsigned char)buf[k+2];
        Edges out;
        for(int j=k+7;j<k+7+m*5;j+=5){
            int x=flip((unsigned char)buf[j]);Id next=reflect(get(buf,j+1));
            out.emplace_back(x,next);
        }
        sort(out.begin(),out.end());
        Id other=make(b,d,reflect(get(buf,k+3)),out);
        reflected[n]=other;return other;
    }
} dag;
struct Entry{
    int b=-1;
    Id id[2]={0,0};
};
struct Reader{
    string mem;const char *p;
    vector<int> nums;vector<Id> tasks;
    Edges edge;
    explicit Reader(const string& path){
        auto f=gzopen(path.c_str(),"rb");insist(f,"gzip");
        gzbuffer(f,1<<18);vector<char> v(1<<20);
        for(;;){
            int n=gzread(f,v.data(),v.size());insist(n>=0,"gzip data");if(!n)break;
            mem.append(v.data(),n);
        }
        insist(gzclose(f)==Z_OK,"gzclose");
        auto i=mem.find("\"proofs\"");insist(i!=string::npos,"proofs");
        p=mem.c_str()+i+8;take(':');take('[');
    }
    void ws(){while(*p&&*p<=32)++p;}
    bool test(char c){ws();if(*p!=c)return false;++p;return true;}
    void take(char c){insist(test(c),"proof JSON");}
    int number(){ws();bool neg=*p=='-';if(neg)++p;int v=0;
        insist(*p>='0'&&*p<='9',"integer");
        while('0'<=*p&&*p<='9')v=v*10+(*p++-'0');
        return neg?-v:v;
    }
    Id tactic(int len){
        tasks.clear();take('[');
        do{
            nums.clear();take('[');do{nums.push_back(number());}while(test(','));take(']');
            ++dag.rows;insist(nums.size()>=3,"compact");
            int b=nums[0],d=nums[1],f=nums[2];
            Id def=0;edge.clear();
            if(f==-3){
                // A default child must be attainable without a virtual pass,
                // even at the last possible decision ply of a 35-ply line.
                def=tasks.at(nums.at(3));
                for(int j=4;j<int(nums.size());j+=2)edge.emplace_back(nums[j],tasks.at(nums.at(j+1)));
                dag.largest=max(dag.largest,int(edge.size()));
                insist(int(edge.size())<225-(35-d+1),"pass-only child");
            }else if(f>=0)edge.emplace_back(f,tasks.at(nums.at(3)));
            else insist((f==-1&&d==3)||(f==-2&&d==1),"terminal");
            tasks.push_back(dag.make(b,d,def,edge));
        }while(test(','));
        take(']');insist(!tasks.empty()&&len+dag.depth(tasks.back())<=35,"tactic horizon");
        return tasks.back();
    }
    bool next(Key& k,Entry& e){
        if(test(']'))return false;
        test(',');take('[');take('"');
        uint8_t xy[36];int n=0;
        for(;*p!='"';p+=2){
            int a=16*hex1(p[0])+hex1(p[1]);insist(a<N&&n<35,"square");xy[n++]=a;
        }
        take('"');take(',');ws();
        insist(n>=4&&xy[0]==112,"prefix");
        if(*p=='n'){p+=4;insist(n%2,"upper");e.b=xy[--n];}
        else{insist(!(n%2),"tactical");e.id[0]=tactic(n);}
        for(int i=0;i<n;++i)(i%2?k.W:k.B)|=g.cell[xy[i]];
        take(',');take('"');while(*p!='"'){if(*p=='\\')++p;++p;}++p;take(']');
        ++dag.raw;return true;
    }
};
unordered_map<Key,int,Hash> pins;
struct Volume{
    bool mirror;
    unordered_map<Key,Entry,Hash> entries;
    Volume(const string& path,int mir,int count):mirror(mir){
        entries.reserve(count);
        Reader reader(path);
        for(;;){
            Key k;Entry a;if(!reader.next(k,a))break;
            insist(entries.emplace(k,a).second,"duplicate");
        }
        insist(entries.size()==size_t(count),"count");
    }
    Id solve(Key k,int n){
        auto it=entries.find(k);bool rev=false;
        if(it==entries.end()&&mirror){it=entries.find({flip(k.B),flip(k.W)});rev=true;}
        insist(it!=entries.end(),"no child");
        Entry& e=it->second;Id& id=e.id[rev];++dag.refs;
        if(id)return id;
        if(e.b<0){insist(rev,"empty");return id=dag.reflect(e.id[0]);}
        int b=rev?flip(e.b):e.b;
        ++dag.upper;
        M dep;int verdict=judge(k.B,k.W,b,dep);
        if(verdict==FIVE)return id=dag.make(b,1,0,{});
        insist(verdict==OK&&n<=32,"upper illegal");
        M T=k.B|g.cell[b], ends=wins(T,k.W);
        Edges options;int d=1;
        for(M free=g.all&~(T|k.W);free;){
            int w=free.first();M t=g.cell[w];free=free&~t;
            Key next{T,k.W|t};M available=ends&~t;
            Id child=0;
            auto lock=pins.find(next);
            if(available && (lock==pins.end()||bool(available&g.cell[lock->second]))){
                dag.won++;
                if(lock!=pins.end()){child=dag.make(lock->second,1,0,{});dag.pinWin++;}
            }else child=solve(next,n+2);
            d=max(d,dag.depth(child));options.emplace_back(w,child);
        }
        // Use the most frequent continuation only on genuinely free cells.
        Id def=0;size_t count=0;
        if(!ends){
            vector<Id> all;for(auto [w,k]:options)all.push_back(k);
            sort(all.begin(),all.end());
            for(size_t i=0,j;i<all.size();i=j){
                j=i+1;while(j<all.size()&&all[j]==all[i])++j;
                if(j-i>count){count=j-i;def=all[i];}
            }
        }
        Edges edges;for(auto opt:options)if(opt.second!=def)edges.push_back(opt);
        insist(n+d+2<=35,"upper horizon");
        return id=dag.make(b,d+2,def,edges);
    }
};
int main(){
    auto start=chrono::steady_clock::now();
    int n;cin>>n;
    while(n--){
        string h;int b;cin>>h>>b;Key k;bool w=false;
        for(int j=0;j<int(h.size());j+=2){
            int c=16*hex1(h[j])+hex1(h[j+1]);
            if(c==255)w=true;else(w?k.W:k.B)|=g.cell[c];
        }
        pins[k]=b;
    }
    int m;cin>>m;ofstream result("roots.tsv");
    for(int i=0;i<m;i++){
        string path;int mir,cnt,num;cin>>path>>mir>>cnt>>num;
        Volume v(path,mir,cnt);
        int a=0;
        for(int j=0;j<num;j++){
            int w,b,x,d;cin>>w>>b>>x>>d;
            Key key{g.cell[112]|g.cell[b],g.cell[w]|g.cell[x]};
            Id id=v.solve(key,4);
            int got=dag.depth(id)+4;a=max(a,got);
            insist(mir?got<=d:got==d,"depth disagrees with release");
            result<<w<<' '<<b<<' '<<x<<' '<<id<<' '<<got<<' '<<i<<'\n';
        }
        if(mir)insist(a==31,"E11");
        cerr<<path<<" raw "<<dag.raw<<" rows "<<dag.rows<<" upper "<<dag.upper<<" unique "<<dag.off.size()
            <<" MB "<<dag.buf.size()/1e6<<" sec "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<endl;
    }
    ofstream file("policy.bin",ios::binary);file.write(dag.buf.data(),dag.buf.size());insist(bool(file),"write");
    cout<<"ids "<<dag.off.size()<<" refs "<<dag.refs<<" implicit "<<dag.won<<" lockwin "<<dag.pinWin<<" maxOverrides "<<dag.largest<<" edges "<<dag.edgeCount<<"\n";
}
