#include "../math_proof/cover.c"
/* Results for a selected set of physical replies, or for the single pass probe.
   Every caller supplies its actual prefix. Pass never counts as an actual reply. */
int subset(const uint8_t *p,int n,const uint8_t *attacks,int count,
           const uint8_t *squares,int options,uint8_t *depth) {
    if(n<1 || n>33 || !(n&1) || count<0 || count>8 || options<0 || options>226)return 0;
    Board a;board_init(&a);
    for(int j=0;j<n;++j){
        if(p[j]>=CELLS || (j && !(j&1) && !near(&a,p[j])) ||
           !board_play(&a,p[j]) || a.reason) return 0;
    }
    for(int j=0;j<options;j++){
        int w=squares[j];Board v=a;
        if(w==CELLS)v.next=BLACK;
        else if(w>CELLS || !board_play(&v,w))return 0;
        if(v.reason)continue;
        for(int i=0;i<count;i++){
            depth[j*count+i]=prove(v,attacks+i*STRIDE,35-n-1);
        }
    }
    return 1;
}
