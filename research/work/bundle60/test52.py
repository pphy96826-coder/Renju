from playwright.sync_api import sync_playwright
from cases52 import *
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--disable-extensions','--disable-sync'])
    page=b.new_page();bugs=[];page.on('pageerror',lambda e:bugs.append(str(e)))
    page.set_default_timeout(25000);page.goto((D/'Tree-v52.html').as_uri(),timeout=90000)
    page.wait_for_function('window.ready===true')
    meta=json.loads((current52()/'delta.json').read_bytes())
    for width in [390,1150]:
        page.set_viewport_size(dict(width=width,height=930))
        counts=page.evaluate("""()=>{
        let n=0,closed=0,leaves=0,h=0,ow=()=>document.documentElement.scrollWidth>window.innerWidth;
        for(let i=0;i<roots.length;i++){
            $('roots').children[i].click();
            if(ow()||$('replies').children.length!==8)throw Error('root');
            for(let l=0;l<root.paths.length;l++){
                let seq=root.paths[l],j=root.id;
                for(let k=2;k<seq.length;k+=2){
                    let z=rows[j],w=z[2].indexOf(seq[k+1]);if(z[1]!==seq[k]||w<0||z[0]!==3)throw Error('bad path');
                    j=z[3][w]
                }
                if(j!==-1)throw Error('not pending');
                h++
            }
            $('next').click();if(at().j!==-1||$('status').textContent!=='待搜索'||ow())throw Error('jump');
            $('back').click();if(at().j<0||!$('replies').children.length)throw Error('back');
            $('reset').click();
            for(let j=0;j<8;j++){
                $('replies').children[j].click();n++;
                if(ow()||at().p.length!==4||status(at().j)[0]==='miss')throw Error('branch');
                if(at().j>=0&&rows[at().j][0]===0){
                   closed++;
                   let steps=0;while(!$('long').hidden&&steps++<17)$('long').click();
                   if(steps>=17||at().j===-1||!$('digest').textContent||!['1','2'].includes(String(rows[at().j][0]))||ow())throw Error('proof path');
                   leaves++
                }
                $('reset').click()
            }
        }
        openRoot(0);
        for(let b of $('demo').querySelectorAll('button')){b.click();if($('explain').hidden||status(at().j)[0]!=='good'||ow())throw Error('demo')}
        if(!demos[0].ref)throw Error('no comparison');
        for(let i=0;i<demos.length;i++)if(demos[i].ref){$('demo').querySelectorAll('button')[i].click();if($('compare').hidden||document.querySelectorAll('#compare svg').length!==2||ow())throw Error('chart')}
        $('back').click();if(!$('compare').hidden)throw Error('stale comparison');
        const f=demos.findIndex(d=>d.all);
        if(f<0)throw Error('missing full set');
        $('demo').querySelectorAll('button')[f].click();
        if($('allMoves').hidden||$('pick').options.length!==143||ow())throw Error('move selector');
        for(let w of demos[f].order){
          $('pick').value=String(w);$('pick').onchange();
          if(at().p.length!==14||at().p[13]!==w||!$('digest').textContent||status(at().j)[0]!=='good'||!$('allMoves').hidden)throw Error('missing witness');
          $('back').click()
        }
        if(document.querySelectorAll('#quick button').length!==closed)throw Error('shortcuts');
        for(let b of $('quick').querySelectorAll('button')){b.click();if(at().p.length!==4||status(at().j)[0]!=='good')throw Error('closed hint')}
        for(let k=0;k<3;k++){openRoot(0);let pair=axis.filter(x=>x.w!==x.donor&&axis.indexOf(x)<axis.findIndex(y=>y.w===x.donor))[k];
          $('axes').children[k].click();if(at().p[3]!==pair.w||ow())throw Error('axis');
          $('axes').children[k].click();if(at().p[3]!==pair.donor||ow())throw Error('mirror')}
        openRoot(0);document.querySelector('#board g').dispatchEvent(new MouseEvent('click'));if(at().p.length!==4)throw Error('board');
        $('steps').children[0].click();if(at().p.length!==2)throw Error('steps');
        return [n,closed,leaves,h]
        }""")
        assert not bugs and counts==[64,len(meta['all4']),len(meta['all4']),meta['missing']],(bugs,counts)
        print(width,counts,flush=True)
        page.screenshot(path=f'board52-{width}.png',full_page=True)
    b.close()


