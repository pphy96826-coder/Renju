"""Offline UI regression for both narrow and wide viewports. Run after build_tree.py."""
from playwright.sync_api import sync_playwright
from tree_cases67 import *

doc = current(VERSION)
read_meta = lambda name: json.loads((doc / name).read_bytes())
report = read_meta('pressure.json')
old = json.loads((current(PREVIOUS)/'pressure.json').read_bytes())
meta = read_meta('delta.json')
baseline = {(r['white'],d['white']) for r in old['rows'] for d in r['white4'] if d['solved']}
proved = {(r['white'],d['white']) for r in report['rows'] for d in r['white4'] if d['solved']}
altfile = D/'v53'/'alternates.json'
extras = json.loads(altfile.read_bytes()) if altfile.exists() else []
open_four = {(r['white'], d['white']):d['black'] for r in report['rows'] for d in r['white4'] if not d['solved']}
extras = [x for x in extras if (group(x['p'][1:2]), group(x['p'][3:4])) in open_four
          and group([x['b']]) != open_four[(group(x['p'][1:2]), group(x['p'][3:4]))]]
def split(plan):
    ranks = [i for g in plan['groups'] for i in g['indices']]
    return sum(i < 4 for i in ranks), sum(i >= 4 for i in ranks)


earlier, later = split(read_meta('next.json'))
was_a, was_b = split(json.loads((current(PREVIOUS)/'next.json').read_bytes()))
want = dict(early=earlier, late=later, verified=report['verified'], lines=sum(len(r['white4']) for r in report['rows']), done=len(proved),
            pending=meta['missing'], groups=meta['open'], fresh=len(proved-baseline),
            six=sum(len(h)==12 for h in read_meta('frontier.json')['paths']),
            alternates=len(extras), altproofs=sum(len(x['solved']) for x in extras))
# Independent check using the outstanding white replies, rather than display links.
edges = {key51(z['path']):z for z in read_meta('edges.json')['open']}
def missing_below(q):
    z = edges.get(key(q))
    if not z:
        return {key(q)}
    return set().union(*(missing_below(q+bytes([z['b'],w])) for w in z['need']))


expected = {}
for k,z in edges.items():
    pending = missing_below(bytes.fromhex(z['path']))
    if len(pending)==1:
        expected[k] = next(iter(pending))


def colored(q):
    return tuple(frozenset(q[c::2]) for c in (0,1))


def check_estimates(display):
    # Compute each colored-board union directly from raw task lists and the
    # unresolved AND graph, independently from the viewer payload.
    src = D/f'v{VERSION}'/'joint.json'
    todo = json.loads(src.read_bytes())['todo'] if src.exists() else {}
    estimates = {key51(h):{colored(bytes.fromhex(t)) for t in ts} for h,ts in todo.items()}
    counted = 0
    for q,paths,amounts,lines in display:
        assert amounts == [len(estimates[key(bytes(t))]) if todo else None for t in paths]
        p = bytes(q)
        for w,shown in lines:
            z = edges.get(key(p))
            if not todo or not z or w not in z['need']:
                assert shown is None, 'spurious estimate'
                continue
            gaps = missing_below(p+bytes([z['b'],w]))
            tasks = set().union(*(estimates[k] for k in gaps))
            assert shown == len(tasks), (p,w,shown,len(tasks))
            counted += 1
    print('white-four estimates',counted,'distinct planned boards',len(set().union(*estimates.values())),flush=True)


CHECK = r"""()=>{
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 const fits=()=>document.documentElement.scrollWidth<=window.innerWidth;
 const click=id=>$(id).click();
 const stats={early:0,late:0,verified:0,lines:0,done:0,pending:0,groups:0,fresh:0,six:0,alternates:0,altproofs:0};
 const longest=new Map();
 function distance(j){
  if(longest.has(j))return longest.get(j);
  const z=rows[j];
  assert(z&&z[0]<3,'unproved child');
  let answer=z[0]===1?2*z[1].length-1:1;
  if(z[0]===0){
   answer=2+Math.max(...z[3].map(distance));
   assert(z[5]===answer&&answer===2+distance(z[3][z[4]]),'longest path');
  }
  longest.set(j,answer);return answer;
 }
 function locate(r,p){
  let j=r.id;
  assert(same(r.p,p.slice(0,2)),'wrong root');
  for(let i=2;i<p.length;i+=2){
   let z=rows[j];assert(z&&z[0]===3&&p[i]===z[1],'gap continuity');
   let d=z[2].indexOf(p[i+1]);assert(d!==-1,'unknown white');j=z[3][d];
  }
  return j
 }
 // Independent of the builder, follow each white-four branch and match by
 // colored board. A representative task may start in another white-four line.
 const pos=p=>p.map((v,i)=>v+(i%2)*225).sort((a,b)=>a-b).join(',');
 function checkLines(r){
  const ranks=new Map(r.paths.map((p,i)=>[pos(p),r.lastRanks[i]]));
  const total=new Set(),top=rows[r.id];
  assert(ranks.size===r.pending,'duplicate task');
  for(let k=0;k<r.details.length;k++){
   const gaps=new Set(),seen=new Set(),d=r.details[k];
   function trace(p,j){
    if(j<0){gaps.add(pos(p));return}
    const z=rows[j];if(z[0]!==3||seen.has(j))return;
    seen.add(j);
    z[3].forEach((child,i)=>trace([...p,z[1],z[2][i]],child))
   }
   trace([...r.p,top[1],top[2][k]],top[3][k]);
   let n=0;
   for(const board of gaps){
    assert(ranks.has(board),'unranked gap');total.add(board);
    if(ranks.get(board)>=5)n++
   }
   const card=$('replies').children[k],tag=card.querySelector('.lateCount');
   assert(gaps.size===d.pending&&card.scrollWidth<=card.clientWidth+1,'line count or width');
   const hint=card.querySelector('.estimate');
   assert(Number.isInteger(d.estimate)?hint?.textContent==='预计后续 '+d.estimate+' 个局面':!hint,'estimate badge');
   if(!gaps.size)assert(d.solved&&!tag,'solved with gaps');
   else{
    assert(!d.solved&&tag&&d.late===n&&tag.textContent==='第 5–8 选 '+n,'late count');
    assert(card.querySelector('.lineCounts').firstElementChild.textContent==='待查 '+gaps.size,'pending label')
   }
  }
  assert(total.size===r.pending,'coverage of shared gaps');
  const k=r.details.findIndex(x=>!x.solved);
  if(k>=0){
   const d=r.details[k],late=d.late;
   delete d.late;render();
   assert(!$('replies').children[k].querySelector('.lateCount'),'fabricated rank count');
   d.late=late;render()
  }
 }
 assert(fits(),'initial width');
 if(!$('rankDepth').hidden){
  clickDepth(true);
  let total=[0,0];
  for(let tr of $('depthRows').rows){
   const [a,b,n]=Array.from(tr.cells).slice(1).map(td=>Number(td.textContent));
   assert(a+b===n,'depth counts');total[0]+=a;total[1]+=b
  }
  assert(total.every((count,k)=>count===Number($(k?'totLate':'totEarly').textContent.split('→')[1])),'depth total');
  clickDepth(false)
 }
 function clickDepth(open){
  $('rankDepth').querySelector('summary').click();assert($('rankDepth').open===open&&fits(),'depth width')
 }
 for(let i=0;i<roots.length;i++){
  $('roots').children[i].click();
  assert(root===roots[i]&&fits()&&$('replies').children.length===8,'root');
  assert(!root.verified===$('closedNote').hidden,'closed note');
  checkLines(root);
  if(root.verified){
   stats.verified++;
   assert(!root.pending&&!root.groups.length&&!root.six.length&&root.details.every(x=>x.solved),'closed state');
   assert(root.plies===2+distance(root.id)&&root.plies<=35&&$('digest').textContent,'closed proof');
   assert($('roots').children[i].classList.contains('closed')&&$('next').disabled&&$('parents').disabled&&$('six').disabled,'closed controls');
   let n=0;
   while(!$('long').hidden&&n++<17)click('long');
   assert(n<17&&at().p.length+distance(at().j)===root.plies&&$('digest').textContent,'closed longest line');
   click('reset');assert(at().j===root.id&&$('back').disabled,'closed return')
  }
  for(let p of root.paths){assert(locate(root,p)===-1,'missing board');stats.pending++}
  if(root.pending){
   click('next');assert(at().j===-1&&$('status').textContent==='待搜索'&&fits(),'next task');
   click('back');assert(at().j>=0&&$('replies').children.length===8,'back');click('reset')
  }else assert($('next').disabled,'no tasks');
  assert($('rankNav').hidden===!root.pending,'rank panel');
  assert(root.lastRanks.length===root.pending,'rank count');
  for(let [j,p] of root.paths.entries()){
   const parent=rows[locate(root,p.slice(0,-2))];
   assert(parent[2].indexOf(p.at(-1))+1===root.lastRanks[j],'actual white rank')
  }
  for(let k of [1,2,0]){
    const ids=root.paths.map((p,j)=>j).filter(j=>!k||(root.lastRanks[j]<=4?1:2)===k);
    const b=$(rankIds[k]);
    assert(b.disabled===!ids.length&&parseInt(b.querySelector('span').textContent)===ids.length,'rank count display');
    if(!ids.length)continue;
    b.click();
    assert(fits()&&b.getAttribute('aria-pressed')==='true'&&rankMode===k,'select rank filter');
    for(let n=0;n<(k?ids.length:1);n++){
      if(n)click('next');
      const j=ids[n],r=root.lastRanks[j];
      assert(cursor===j&&at().j===-1&&same(at().p,root.paths[j])&&!$('rankState').hidden,'rank jump');
      assert($('rankState').textContent.includes('第 '+r+' 选')&&$('status').textContent==='待搜索','pending only');
      if(k===1)stats.early++;if(k===2)stats.late++
    }
    if(k){
      b.click();assert(cursor===ids[0]&&same(at().p,root.paths[ids[0]]),'rank wrap');
      click('back');assert(at().j>=0&&$('rankState').hidden,'rank back')
    }
  }
  click('reset');assert(rankMode===0&&$('rankState').hidden,'rank reset');
  assert($('six').disabled===(root.six.length===0),'six readiness');
  if(root.six.length){
   for(let index of root.six){
    click('six');stats.six++;
    assert(at().j===-1&&at().p.length===6&&same(at().p,root.paths[index]),'white 6 cycle');
    assert(panel==='gaps'&&mode==='six'&&groupList[slot].id===stack[1].j,'white 6 parent')
   }
   assert(fits(),'white 6 width');click('reset')
  }
  if(root.groups.length){
   click('parents');
   assert(mode==='all'&&panel==='gaps'&&$('parent').options.length===root.groups.length,'all groups');
   for(let k=0;k<root.groups.length;k++){
    const g=root.groups[k];
    $('parent').selectedIndex=k;$('parent').onchange();stats.groups++;
    assert(same(at().p,g.p)&&g.id===at().j&&g.id===locate(root,g.p),'parent');
    const z=rows[g.id],items=$('siblings').querySelectorAll('[data-index]');
    assert(z[0]===3&&items.length===g.need&&z[3].filter(j=>j<0).length===g.direct,'pending siblings');
    for(let item of items){
     const n=Number(item.dataset.index);assert(z[3][n]===-1||rows[z[3][n]][0]===3,'solved as pending');
    }
    if(k<2){items[0].click();assert(at().j===z[3][Number(items[0].dataset.index)],'child jump');click('back')}
   }
   click('nextParent');assert(slot===0,'group wrap');click('prevParent');
   assert(slot===groupList.length-1&&fits(),'previous group');click('reset')
  }else assert($('parents').disabled,'no groups');
  for(let k=0;k<root.details.length;k++){
   $('replies').children[k].click();stats.lines++;
   assert(at().p.length===4&&status(at().j)[0]!=='miss'&&fits(),'white 4');
   let detail=root.details[k],solved=status(at().j)[0]==='good';
   assert(detail.solved===solved,'white 4 status');
   const few=Number.isInteger(detail.estimate)&&detail.pending>0&&detail.pending<=4;
   assert($('few').hidden===!few,'small queue');
   if(few){
    assert($('fewButtons').children.length===detail.pending&&$('fewTitle').textContent.includes(estimateText(detail.estimate)),'small queue count');
    const start=at().p;
    for(let a=0;a<detail.pending;a++){
     const button=$('fewButtons').children[a],task=Number(button.dataset.task);
     button.click();
     assert(at().j<0&&same(at().p.slice(0,4),start)&&pos(at().p)===pos(root.paths[task]),'small queue destination');
     assert(!$('gapEstimate').hidden&&$('gapEstimate').textContent===estimateText(root.estimates[task])&&fits(),'gap estimate');
     $('steps').children[1].click();
     assert(same(at().p,start)&&!$('few').hidden&&$('gapEstimate').hidden,'restore line')
    }
   }
   if(solved){
    stats.done++;
    let target=4+distance(at().j),n=0;
    assert(target<=35&&target===detail.plies,'ply count');
    while(!$('long').hidden&&n++<17)click('long');
    assert(n<17&&$('digest').textContent&&[1,2].includes(rows[at().j][0]),'proof line');
    assert(at().p.length+distance(at().j)===target&&fits(),'horizon')
   }
   click('reset')
  }
 }
 if(singles.length){
  assert(!$('single').hidden&&$('oneChoice').options.length===singles.length,'one count');
  click('single');
  for(let k=0;k<singles.length;k++){
   const {i,g}=singles[k];
   $('oneChoice').selectedIndex=k;$('oneChoice').onchange();
   assert(panel==='onePanel'&&oneIndex===k&&root===roots[i]&&fits(),'one menu');
   assert(pos(g.target)===pos(root.paths[g.task]),'one task identity');
   const amount=root.estimates[g.task];
   assert(Number.isInteger(amount)?!$('oneEstimate').hidden&&$('oneEstimate').textContent===estimateText(amount):$('oneEstimate').hidden,'only gap estimate');
   assert(same(at().p,g.p)&&at().j===g.id&&locate(root,g.p)===g.id,'one parent');
   click('oneGap');
   assert(at().j===-1&&same(at().p,g.target)&&same(at().p.slice(0,g.p.length),g.p),'one gap');
   assert($('status').textContent==='待搜索'&&!$('rankState').hidden&&fits(),'one state');
   assert($('gapEstimate').textContent===$('oneEstimate').textContent,'shared count');
   click('oneTop');assert(same(at().p,g.p)&&at().j===g.id,'one return')
  }
  if(singles.length>1){
   click('oneNext');assert(oneIndex===0,'one next');
   click('onePrev');assert(oneIndex===singles.length-1,'one previous')
  }
  click('next');assert(panel===''&&at().j===-1,'single to ordinary jump');click('reset')
 }else assert($('single').hidden,'empty singles');
 const selector=$('releaseSelect');
 assert($('releaseNav').hidden===!additions.length,'release visibility');
 if(additions.length){
  assert(selector.options.length===additions.length+1,'release navigation');
  for(const [idx,d] of additions.entries()){
   selector.value=String(idx);selector.onchange();
   assert(same(at().p,d.p)&&at().j===d.id&&releaseIndex===idx&&fits(),'v__VERSION__ navigation');
   assert(status(at().j)[0]==='good'&&$('releaseDigest').textContent.includes(d.digest)&&$('latestHeading').textContent.includes('v__VERSION__'),'v__VERSION__ digest');
   assert($('latestLeft').children.length===d.left.length,'v__VERSION__ siblings');
   if(d.kind===0){
    assert($('replies').children.length===8&&rows[at().j][1]===d.b,'v__VERSION__ action');
    for(let i=0;i<8;i++){
     $('replies').children[i].click();assert(status(at().j)[0]==='good','v__VERSION__ reply');click('back')
    }
   }
   let steps=0,limit=d.p.length+distance(d.id);
   while(!$('long').hidden&&steps++<17)click('long');
   assert(steps<17&&at().p.length+distance(at().j)===limit&&limit<=35,'v__VERSION__ longest');
   selector.value=String(idx);selector.onchange();click('back');
   assert($('replies').children[d.rank-1].textContent.includes('v__VERSION__'),'parent badge');
   $('replies').children[d.rank-1].click();assert(releaseIndex===idx,'reenter new proof')
  }
  click('releaseNext');assert(releaseIndex===0,'release next wraps');
  click('releasePrev');assert(releaseIndex===additions.length-1,'release previous wraps')
 }
 assert($('switchBox').hidden===!replacements.length,'switch box');
 if(replacements.length){
  const first=additions.length<=4?additions.length:0;
  const links=$('switchLinks').children;
  assert(links.length===first+replacements.length,'switch links');
  for(let n=0;n<first;n++){
   links[n].click();assert(releaseIndex===n&&$('oldNote').hidden,'direct only')
  }
  for(const [k,d] of replacements.entries()){
   links[first+k].click();
   assert(same(at().p,d.p)&&at().j===d.id&&releaseIndex===-1&&fits(),'new black');
   assert(!$('latestNote').hidden&&!$('oldNote').hidden&&$('latestHeading').textContent.includes('换着闭合'),'new status');
   assert($('releaseDigest').textContent.includes(d.digest)&&d.digest===d.source,'replacement digest');
   assert($('oldHeading').textContent.includes(co(d.old))&&$('oldHeading').textContent.includes(co(d.b)),'replacement move');
   const node=rows[d.id];assert(status(d.id)[0]==='good'&&node[1]===d.b&&d.old!==d.b,'replacement proof');
   $('oldDetails').querySelector('summary').click();
   assert($('oldDetails').open&&$('oldPreview').querySelectorAll('svg').length===1&&fits(),'comparison');
   for(const [i,route] of d.removed.entries()){
    if(d.removed.length>1)$('oldPaths').children[i].click();
    assert(same(route.slice(0,d.p.length),d.p)&&route[d.p.length]===d.old,'retired path');
    assert(!$('oldPreview').querySelector('g[data-i]')&&!root.paths.some(p=>pos(p)===pos(route)),'retired node counted');
    for(let j=d.p.length;j<route.length;j++){
     $('oldSteps').children[j-d.p.length].click();
     assert($('oldLine').textContent===route.slice(0,j+1).map(co).join(' ')&&at().j===d.id,'retired board isolated');
     assert(fits()&&$('status').textContent==='已复验','comparison layout')
    }
    assert($('oldStatus').textContent.includes('未获得证明'),'retired status')
   }
   if(node[0]===0)for(let i=0;i<8;i++){
    $('replies').children[i].click();assert(status(at().j)[0]==='good'&&$('oldNote').hidden,'new continuation');click('back')
   }
   let steps=0,limit=d.p.length+distance(d.id);
   while(!$('long').hidden&&steps++<17)click('long');
   assert(steps<17&&at().p.length+distance(at().j)===limit&&limit<=35,'switched horizon');
   links[first+k].click();click('back');
   const card=$('replies').children[d.rank-1];
   assert(card.textContent.includes('换着闭合')&&!card.textContent.includes('已补证'),'switched parent label');
   card.click();assert(same(at().p,d.p)&&!$('oldNote').hidden,'switch return')
  }
  $('g8Link').firstElementChild.click();const child=replacements[0].g8;
  assert(same(at().p,child.p)&&at().j===child.id&&!$('g8Note').hidden&&$('g8Digest').textContent.includes(child.digest),'G8 details');
  assert($('replies').children.length===8&&fits(),'G8 children');
  for(let i=0;i<8;i++){
   $('replies').children[i].click();assert(status(at().j)[0]==='good'&&$('g8Note').hidden,'white eight');click('back')
  }
  click('back');assert(at().j===replacements[0].id&&!$('oldNote').hidden,'G8 to J7');
  click('reset');assert($('oldNote').hidden,'stale comparison')
 }
 const recent=$('latestNav').querySelector('button');
 assert(recent&&!$('latestNav').hidden&&recent.textContent.includes('白 12 D9')&&$('repairNav').textContent.includes('v60'),'versioned cases');
 recent.click();
 assert(same(at().p,newest.p)&&!$('latestNote').hidden&&$('latestHeading').textContent.includes('第 8 选')&&$('releaseDigest').textContent.includes(newest.digest)&&fits(),'latest case');
 assert($('replies').children.length===8&&$('latestLeft').children.length===newest.left.length,'D9 coverage');
 for(let i=0;i<8;i++){
  $('replies').children[i].click();assert(status(at().j)[0]==='good'&&$('latestNote').hidden,'D9 response');click('back')
 }
 for(let i=0;i<newest.left.length;i++){
  $('latestLeft').children[i].click();assert(at().p.at(-1)===newest.left[i]&&status(at().j)[0]!=='good','sibling gap');click('back');
  assert($('replies').children[7].textContent.includes('v61'),'D9 promoted');$('replies').children[7].click()
 }
 let d9moves=0,limit=at().p.length+distance(at().j);
 while(!$('long').hidden&&d9moves++<17)click('long');
 assert(d9moves<17&&at().p.length+distance(at().j)===limit&&limit<=35,'D9 horizon');
 click('reset');assert($('latestNote').hidden,'reset D9');
 const patches=[...$('repairNav').querySelectorAll('button')];
 assert(patches.length===repairs.length&&$('repairNav').hidden===!patches.length,'repair links');
 for(let [k,b] of patches.entries()){
  const d=repairs[k];b.click();const top=at().j,z=rows[top];
  assert(same(at().p,d.p)&&z[0]===0&&z[1]===d.b&&$('digest').textContent&&fits(),'adopted proof');
  assert(!$('repairNote').hidden&&$('repairHeading').textContent.includes('已证 8 / 8')&&$('replies').children.length===8,'repair stages');
  assert($('replies').querySelectorAll('.repaired').length===d.old.length,'marked responses');
  for(let [m,w] of d.old.entries()){
   const i=z[2].indexOf(w);
   assert(i>=0&&$('replies').children[i].textContent.includes('已补证'),'missing marker');
   $('repairGaps').children[m].click();
   assert(at().j===z[3][i]&&at().p.at(-1)===w&&status(at().j)[0]==='good'&&$('repairNote').hidden,'restored child');
   click('back');assert(at().j===top&&fits(),'return from restored proof')
  }
  for(let [m,x] of d.origins.entries()){
   if(!x.jump)continue;
   $('repairSources').children[m].click();
   assert(at().p.at(-1)===x.w&&rows[at().j][1]===d.b&&status(at().j)[0]==='good','source board');
   b.click()
  }
  let n=0,target=d.p.length+distance(top);
  while(!$('long').hidden&&n++<17)click('long');
  assert(n<17&&at().p.length+distance(at().j)===target&&target<=35,'repair horizon');
  click('reset');assert($('repairNote').hidden,'hide repair')
 }
 assert($('quick').children.length===stats.done,'shortcut count');
 for(let b of $('quick').children){b.click();assert(at().p.length===4&&status(at().j)[0]==='good','quick')}
 for(let b of $('fresh').querySelectorAll('button')){
  stats.fresh++;b.click();assert(root.details[Number(b.dataset.j)].fresh&&$('note').textContent.includes('相较 v__PREVIOUS__ 新增'),'fresh')
 }
 if(alternatives.length){
  click('other');assert(!$('alts').hidden&&fits(),'open alternatives');
  for(let i=0;i<alternatives.length;i++){
   const a=alternatives[i],z=rows[a.id];stats.alternates++;
   $('altList').children[i].click();
   assert(activeAlt()===a&&at().j===a.id&&z[0]===4&&$('long').hidden&&fits(),'alternative');
   const count=root.pending;
   for(let k=0;k<8;k++){
    $('replies').children[k].click();
    assert(activeAlt()===a&&at().p[4]===a.b&&at().p[5]===z[2][k]&&at().j===z[3][k],'alternate path');
    if(at().j<0)assert(!$('digest').textContent&&$('status').textContent==='备选待证','alternate gap');
    else{
     stats.altproofs++;assert($('digest').textContent&&status(at().j)[0]==='good'&&6+distance(at().j)<=35,'alternate proof')
    }
    click('back');assert(at().j===a.id&&root.pending===count,'alternate back')
   }
   const list=[...$('altButtons').children],idx=list.findIndex(b=>b.getAttribute('aria-pressed')==='true');
   list[0].click();assert(!activeAlt()&&at().p.length===4&&rows[at().j][1]!==a.b,'primary');
   $('altButtons').children[idx].click();assert(activeAlt()===a,'switch back');
   click('back');assert(at().p.length===2&&!activeAlt()&&$('altSwitch').hidden,'alternate exit')
  }
 }else assert($('other').hidden,'empty alternatives');
 openRoot(0);let diagrams=0,exact=0;
 if(demos.length){
  click('pairs');
  for(let i=0;i<demos.length;i++){
   const d=demos[i];$('demo').children[i].click();
   assert(!$('explain').hidden&&status(at().j)[0]==='good'&&rows[at().j][1]===d.b&&fits(),'example');
   if(d.ref){
    diagrams++;assert(!$('compare').hidden&&document.querySelectorAll('#compare svg').length===2,'chart')
   }
   if(d.exact){
    exact++;if(d.jump){$('explain').querySelector('button').click();assert(same(d.src,at().p)&&rows[at().j][1]===d.old,'go to donor')}
   }
  }
  click('reset');assert($('compare').hidden,'stale chart')
 }
 if(fullCase){
  click('full');
  assert(!$('allMoves').hidden&&$('pick').options.length===fullCase.order.length+1&&fits(),'sweep selector');
  for(let w of fullCase.order){
   $('pick').value=String(w);$('pick').onchange();
   assert(at().p.length===fullCase.p.length+2&&at().p.at(-1)===w&&$('digest').textContent&&status(at().j)[0]==='good'&&$('allMoves').hidden,'missing witness');
   click('back')
  }
 }else assert($('full').hidden,'stale all responses');
 const h=roots.findIndex(r=>r.white==='H9');
 if(axis.length){
  const pairs=axis.filter(x=>x.w!==x.donor&&axis.indexOf(x)<axis.findIndex(y=>y.w===x.donor));
  for(let k=0;k<pairs.length;k++){
   openRoot(h);let pair=pairs[k];
   $('axes').children[k].click();assert(at().p[3]===pair.w&&fits(),'axis');
   $('axes').children[k].click();assert(at().p[3]===pair.donor&&fits(),'mirror')
  }
 }
 openRoot(0);document.querySelector('#board g').dispatchEvent(new MouseEvent('click'));assert(at().p.length===4,'board');
 $('steps').children[0].click();assert(at().p.length===2,'breadcrumbs');
 return {stats,diagrams,exact,extra:fullCase?.order.length||0}
}"""

CHECK=CHECK.replace('__VERSION__',str(VERSION)).replace('__PREVIOUS__',str(PREVIOUS))
with sync_playwright() as pw:
    chrome = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    b = pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None, headless=True,
                           args=['--disable-background-networking','--disable-extensions','--disable-sync'])
    page = b.new_page(offline=True)
    bugs = []
    page.on('pageerror', lambda e:bugs.append(str(e)))
    page.set_default_timeout(90000)
    page.goto(PAGE.as_uri(), timeout=90000)
    page.wait_for_function('window.ready===true')
    assert page.locator('#totEarly').inner_text()==f'{was_a} → {earlier}'
    assert page.locator('#totLate').inner_text()==f'{was_b} → {later}'
    assert page.title().endswith(f'v{VERSION}')
    assert page.locator('header').inner_text().find(f'v{VERSION}')>=0
    assert page.locator('#seals code').all_text_contents()==[
        f'v{PREVIOUS}　'+digest(current(PREVIOUS)/'delta.json'), f'v{VERSION}　'+digest(doc/'delta.json')]
    added=page.evaluate('additions')
    prior=ranked_gaps(current(PREVIOUS))
    assert sorted(bytes(d['p']).hex() for d in added)==sorted(meta['closed'])
    for d in added:
        q=bytes(d['p']);new_doc=json.loads(gzip.decompress((D/f'v{VERSION}'/'joint-issued'/(q.hex()+'.json.gz')).read_bytes()))
        proof,=new_doc['proofs']
        assert d['version']==VERSION and proof['digest']==d['source'] and d['rank']==prior[key(q)][1]
        if d['digest']==d['source']:assert d['n']==proof['nodes']
        e=edges.get(key(q[:-2]));assert set(d['left'])==(set(e['need']) if e else set())
    print(f'v{VERSION} added',len(added),'identical subtrees',sum(d['digest']==d['source'] for d in added),flush=True)
    switches=page.evaluate('replacements')
    assert {bytes(d['p']).hex():d['b'] for d in switches}==meta.get('switches',{})
    if switches:
        candidate=json.loads((D/'v67/final-J7.json').read_bytes())
        change={candidate['p']:dict(claim=candidate['claim'],old=81)}
        assert len(switches)==1 and switches[0]['b']==113
        g8=switches[0]['g8']
        assert bytes(g8['p']).hex()=='70616281716f'
        support=json.loads(gzip.decompress((D/'v67/support-J7.json.gz').read_bytes()))
        child,=[z for z in support if z['graph']['path']==g8['p']]
        assert g8['digest']==child['digest'] and g8['n']==child['nodes']
        print('white 6 G8',g8['n'],g8['digest'],flush=True)
        old={key51(row['path']):row for row in json.loads((current(PREVIOUS)/'edges.json').read_bytes())['open']}
        retired=set()
        for d in switches:
            p=bytes(d['p']);job=change[p.hex()]
            assert job['claim']['digest']==d['source']==d['digest'] and job['old']==d['old']
            assert old[key(p)]['order']==d['oldOrder'] and d['n']==job['claim']['nodes']
            for route in d['removed']:
                q=bytes(route)
                for j in range(len(p),len(q),2):
                    edge=old[key(q[:j])]
                    assert edge['b']==q[j] and q[j+1] in edge['need']
                retired.add(key(q))
        assert retired==set(map(key51,meta['replaced']))
        assert set(prior)-set(ranked_gaps(doc))==retired|set(map(key51, meta['closed']))
        print('switches',len(switches),'retired',len(retired),'discarded',len(meta['discarded']),flush=True)
    newest=page.evaluate('newest')
    joined=json.loads((D/'v61/joint.json').read_bytes())
    assert newest['source']==joined['digest'] and bytes(newest['p']).hex()==joined['target']=='70607e627d716e5f616f8f5d'
    assert newest['rank']==8 and newest['b']==157 and set(newest['left'])<={63,127,141}
    print('v61 newest',group(newest['p']),newest['n'],newest['digest'],flush=True)
    completed = json.loads((D/'v60/repair-2.json').read_bytes())['completed']
    linked = page.evaluate('repairs.map(d=>[d.p,d.n,d.digest])')
    assert sorted(bytes(q).hex() for q,n,h in linked)==sorted(completed), 'missing adopted target'
    for q,n,h in linked:
        doc = json.loads(gzip.decompress((D/'v60/patch-issued2'/(bytes(q).hex()+'.json.gz')).read_bytes()))
        proof, = doc['proofs']
        assert proof['digest']==h and proof['nodes']==n
    print('adopted cases', [(group(q),n) for q,n,h in linked],flush=True)
    check_estimates(page.evaluate('''roots.map(r=>[r.p,r.paths,r.estimates,r.details.map((x,i)=>[rows[r.id][2][i],x.estimate??null])])'''))
    routes = page.evaluate('singles.map(({g})=>[g.p,g.target])')
    assert len(routes)==len(expected) and {key(bytes(q)):key(bytes(t)) for q,t in routes}==expected
    assert page.evaluate('shared.size')==len(set(expected.values()))
    print('single gap parents',len(expected),'distinct targets',len(set(expected.values())),flush=True)
    fresh_rows = page.evaluate('''() => roots.flatMap(r=>r.details.filter(x=>x.fresh).map(x=>[r.white,x.white]))''')
    assert sorted(map(tuple, fresh_rows))==sorted(proved-baseline), 'new white-four lines'
    page.set_viewport_size(dict(width=340, height=800))
    assert page.evaluate('''()=>roots.every((r,i)=>{
      openRoot(i);
      return document.documentElement.scrollWidth<=innerWidth &&
             [...$('replies').children].every(b=>b.scrollWidth<=b.clientWidth+1)
    })'''), 'narrow white-four cards'
    for width in [390,1150]:
        page.set_viewport_size(dict(width=width, height=930))
        outcome = page.evaluate(CHECK)
        assert not bugs and outcome['stats']==want, (bugs,outcome,want)
        print(width, outcome, flush=True)
        page.screenshot(path=OUTPUT/f'board{VERSION}-{width}.png', full_page=True)
        if switches:
            page.evaluate("()=>{openRelease(replacements[0]);$('oldDetails').open=true}")
            page.screenshot(path=OUTPUT/f'switch{VERSION}-{width}.png',full_page=True)
            page.evaluate("()=>openRoot(0)")
    b.close()
