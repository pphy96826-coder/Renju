"""Replay the actual E11 study in the browser without network access."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
check="""()=>{
 const test=(v,msg)=>{if(!v)throw Error(msg)},fits=()=>document.documentElement.scrollWidth<=innerWidth;
 const click=(key,i)=>$(key).children[i].click(),dot=i=>$('board').querySelector('g[data-i="'+i+'"] circle').dispatchEvent(new MouseEvent('click',{bubbles:true}));
 const well=()=>{
    test($('board').querySelectorAll('svg [data-i]').length===picks.length&&picks.length===$('picks').children.length,'reply count');
    test(p.length<=35&&new Set(p).size===p.length&&seq(p)===$('path').textContent,'path');
    test($('position').textContent.endsWith(co(p.at(-1))),'marker');
    test(fits(),'overflow '+seq(p))
 };
 let total=0,resolved=0,groupsTested=0,direct=0,transposed=0,subs=0,terminal=0;
 $('start').click();test(x===-1&&p.length===3&&picks.length===8,'root');well();
 for(const [i,a] of groups.entries()){
   $('start').click();dot(i);test(g===a&&p[3]===a.w&&o.need===gapCount(a),'white four');
   test($('black').children.length===a.opts.length,'black option count');
   for(const [j,b] of a.opts.entries()){
      click('black',j);test(o===b&&p[4]===b.b&&picks.length===8,'black five');
      test(b.need===b.branches.filter(c=>c.proof===null).length&&!!b.claim===!b.need,'claim consistency');
      if(b.claim)test($('receipt').textContent.includes(b.claim)&&$('story').textContent.includes('已发证'),'parent digest');
      well();groupsTested++;
      for(const [k,u] of b.branches.entries()){
         if(k%2)click('picks',k);else dot(k);
         test(r===u&&p[5]===r.w,'wrong white six');total++;
         if(u.proof===null){
             test(!node&&p.length===6&&$('tag').textContent==='待补'&&$('long').disabled&&picks.length===0,'unproved leaked');
             well()
         }else{
             resolved++;well();
             test(p[6]===graph.nodes[0][1]&&node===graph.nodes[0]&&$('receipt').textContent.includes(graph.digest),'wrong black seven');
             const q=p.slice(0,6),origin=graph.path;
             test(q.every((w,t)=>origin.indexOf(w)>=0&&origin.indexOf(w)%2===t%2),'transposition');
             if(q.some((w,t)=>w!==origin[t]))transposed++;
             if(node[0]===0){
                direct++;
                const root=node;
                test(picks.length===8&&picks.every((a,t)=>a.w===root[2][t]&&a.ok),'white eight order');
                const index=k%8;dot(index);
                test(p[7]===root[2][index]&&node===graph.nodes[root[3][index]]&&p[8]===node[1],'black nine');
                subs++;$('back').click();test(node===root&&r===u,'step back')
             }
             if(k===0||resolved<=3){
                const end=6+node.at(-1);
                while(tip!=null){$('long').click();test(line.length<=15,'loop')}
                test(node[0]!==0&&p.length-1+node.at(-1)===end,'longest');
                if(node[0]===1)test($('terminal').children.length===node[2].length,'continuous four');
                terminal++;well();click('crumbs',5);test(line.length===1&&p.length===7,'crumb')
             }
         }
         if(u.shared.length){
            click('actions',1);test(r!==u&&r.proof===u.proof&&r.shared.some(t=>t[0]===i&&t[1]===j&&t[2]===k),'same board');
            click('actions',1);test(r===u,'shared return')
         }
         $('home').click();test(o===b&&p.length===5&&picks.length===8,'home')
      }
   }
 }
 for(const k of Object.keys(sets)){
    $('start').click();test($(k).disabled===!sets[k].length,'empty state');
    if(sets[k].length){$(k).click();test(r===branch(sets[k][0]),'quick navigation');well()}
 }
 $('start').click();const seen=new Set();
 for(const row of schedule.targets){
    $('nextTarget').click();
    test(r.proof===null&&r===branch(row[0]),'scheduled move');
    const code=JSON.stringify([p.filter((_,i)=>i%2===0).sort(),p.filter((_,i)=>i%2===1).sort()]);
    test(!seen.has(code),'duplicate scheduled board');seen.add(code);
    for(const pt of row) test(branch(pt).proof===null&&schedule.ids[pt[0]]===pt[1],'shared gap')
 }
 test(seen.size===schedule.count&&schedule.targets.flat().length===schedule.routes,'schedule size');
 test(total===S.paths&&resolved===S.proved&&direct===subs&&graphs.length===S.solved,'count');
 showRoute(Math.max(0,startIndex));return {groupsTested,total,resolved,transposed,subs,terminal,scheduled:seen.size}
}"""
def run(html,shots):
    with sync_playwright() as pw:
        chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        browser=pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,args=['--disable-background-networking','--disable-extensions','--disable-sync'])
        page=browser.new_page(offline=True);errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(html.resolve().as_uri())
        assert not errors,errors
        page.wait_for_function('window.ready===true')
        for width in (340,390,1150):
            page.set_viewport_size(dict(width=width,height=1050))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if width==340:continue
            print(width,page.evaluate(check),flush=True)
            if shots:
                page.screenshot(path=HERE/f'eight-{width}.png',full_page=True)
                page.evaluate("showRoute(0);$('proved').click()")
                page.screenshot(path=HERE/f'proof-{width}.png',full_page=True)
                page.evaluate("showRoute(0)")
            assert not errors,errors
        browser.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('page',type=Path,nargs='?',default=HERE/'Eight-v67.html')
    parser.add_argument('--shots',action='store_true')
    args=parser.parse_args();run(args.page,args.shots)
