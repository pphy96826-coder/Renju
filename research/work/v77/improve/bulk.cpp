#include "improve.cpp"
// Universal first White proof hint tied to a fixed prefix and Black reply.
// Only claim a transport after a full v75 replay on each target separately.
extern "C" const char* bulk77(const uint8_t* p,int n,int bound,uint64_t cap,int lock,int s) {
    if(n<3||n>31||!(n&1)||bound<1||bound>19||lock<0||lock>=N||(s&31)<2||(s&31)>17||s<0||s>81)return nullptr;
    Board a;board_init(&a);
    for(int j=0;j<n;j++){
        int b=p[j];
        if(b>=N||(!(j%2)&&!allowed(a,b))||!board_play(&a,b)||a.reason)return nullptr;
    }
    if(!playW(a,PASS))return nullptr;
    try{
        Extra z(cap,s);Tree t;bool cutoff=false;
        try{t=z.choose(a,min(bound,34-n),lock,1,0);}
        catch(const OutOfWork&){cutoff=true;}
        ostringstream out;
        out<<"{\"ticks\":"<<z.ticks<<",\"cutoff\":"<<int(cutoff);
        if(t){
            Export doc;doc.emit(t);
            Sensitive mark;mark.scan(a,Windows(a),t);
            auto wins0=wins(a,WHITE);for(int w:wins0)mark.bad[w]=true;
            out<<",\"nodes\":";doc.write(out);
            out<<",\"targets\":[";
            bool first=true;
            for(int j=0;j<N;j++)if(!mark.bad[j]&&!a.stones[j]){
                if(!first)out<<',';
                out<<j;first=false;
            }
            out<<']';
        }
        out<<'}';output=out.str();return output.c_str();
    } catch(const exception&){return nullptr;}
}
