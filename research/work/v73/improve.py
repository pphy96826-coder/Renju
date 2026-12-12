from pathlib import Path
import sys
s=Path('source73.cpp').read_text()
s=s.replace('pairs[9]={};','pairs[9]={},white3[9]={};')
s=s.replace('            if(old==2 || count[id]==2)', '''            if(old==-24 || count[id]==-24)white3[id/64]^=uint64_t(1)<<(id%64);
            if(old==2 || count[id]==2)''')
s=s.replace('    explicit Windows(const Board& a)', '''    // A White fork at u creates two distinct wins x and y. A quiet
    // Black move outside {u,x,y} cannot stop either threat in time.
    // Intersect these necessary defence sets. Fours bypass this filter
    // because they may force White to block instead of playing u.
    struct Defence {
        int choice[3]={-1,-1,-1};bool danger=false;
        bool allows(int p)const{return !danger||p==choice[0]||p==choice[1]||p==choice[2];}
        void add(int u,int x,int y){
            if(!danger){choice[0]=u;choice[1]=x;choice[2]=y;danger=true;return;}
            for(int& p:choice)if(p!=u&&p!=x&&p!=y)p=-1;
        }
    };
    Defence defend(const Board& a)const{
        Defence d;
        uint8_t found[N]={};
        auto mark=[&](int u,int x){
            if(found[u] && found[u]!=x+1)d.add(u,found[u]-1,x);
            else found[u]=uint8_t(x+1);
        };
        for(int i=0;i<9;++i)for(auto mask=white3[i];mask;mask&=mask-1){
            int x=-1;
            for(int p:T.lines[64*i+__builtin_ctzll(mask)].t)if(!a.stones[p]){
                if(x==-1)x=p;
                else {mark(x,p);mark(p,x);break;}
            }
        }
        return d;
    }
    explicit Windows(const Board& a)''')
s=s.replace('    int locked=-1;', '''    int locked=-1;
    List rootCounter,rootImmediate;
    uint64_t forkSkips=0;''')
s=s.replace('        auto counter=root?wins(a,WHITE):newEnds(a,WHITE);','        auto counter=root?rootCounter:newEnds(a,WHITE);')
s=s.replace('        auto opts=options', '        auto defence=(h>=5 && quiet)?windows.defend(a):Windows::Defence{};\n        auto opts=options')
s=s.replace('            if(h==5 && quiet', '''            if(!defence.allows(b)){
                bool forcing=false;
                for(int id:T.touch[b])if(windows.count[id]==3){forcing=true;break;}
                if(!forcing){++forkSkips;continue;}
            }
            if(h==5 && quiet''')
s=s.replace('            if(!quiet || h<5)continue;', '            if(!quiet || h<5 || !defence.allows(b))continue;')
s=s.replace('        if(root){\n            auto immediate=', '        if(root && h==1){\n            auto immediate=')
s=s.replace('''        Windows windows(b);
        if(h<1)return {};
        // Search''','''        Windows windows(b);
        rootCounter=wins(b,WHITE);
        rootImmediate=wins(b,BLACK);
        if(h<1)return {};
        // Search''')
s=s.replace('''            if(t)return t;
            if(d>=5''','''            if(t)return t;
            if(d==1 && !rootImmediate.empty())return {}; // a different move was prescribed
            if(d>=5''')
s=s.replace('<<s.replayed<<','<<s.replayed<<",\\"fork_skips\\":"<<s.forkSkips<<')
s=s.replace('bool all,int must,int prefer){','bool all,int must,int prefer,bool root){').replace('quiet,all,must,prefer);','quiet,all,must,prefer,root);')
s=s.replace('if(quiet==1 && h>=7 && nf)','if((quiet==1 || (root && h==9)) && h>=7 && nf)')
if 'priority' in sys.argv:
 s=s.replace('            if(prefer>=0){','''            // As in a staged VCF move picker, prioritize live threats.
            // Test this attack ordering only in the unrestricted-threat pass.
            if(quiet>1 && h>=7){
                for(int p:out)if(sc[p]<1000 && windows.potential5(a,p))sc[p]+=4000;
            }
            if(prefer>=0){''')
s=s.replace('auto immediate=wins(a,BLACK);','const auto& immediate=rootImmediate;')
assert 'rootCounter=wins(b,WHITE);' in s and 'rootImmediate=wins(b,BLACK);' in s
Path('mate10.cpp').write_text(s)
