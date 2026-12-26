(() => {
'use strict';
const $ = id => document.getElementById(id);
const paths = {
  keyboard:'<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M6 9h.2M10 9h.2M14 9h.2M18 9h.2M6 12h.2M10 12h.2M14 12h.2M18 12h.2M8 15h8"/>',
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
  upload:'<path d="M12 16V3m-5 5 5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
  chevron:'<path d="m6 9 6 6 6-6"/>',
  text:'<path d="M6 3h9l4 4v14H5V3h1M14 3v5h5M9 12h6m-6 4h4"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.4"/>',
  help:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4.5 2.6Q12 12.5 12 14m0 3h.01"/>',
  expand:'<path d="M4 9V5a1 1 0 0 1 1-1h4m6 0h4a1 1 0 0 1 1 1v4m0 6v4a1 1 0 0 1-1 1h-4m-6 0H5a1 1 0 0 1-1-1v-4"/>',
  contract:'<path d="M9 4v5H4m11-5v5h5M4 15h5v5m6 0v-5h5"/>',
  prev:'<path d="M5 5v14M19 5.5a.6.6 0 0 0-1-.5L8.5 11.5a.6.6 0 0 0 0 1L18 19a.6.6 0 0 0 1-.5Z"/>',
  next:'<path d="M19 5v14M5 5.5a.6.6 0 0 1 1-.5l9.5 6.5a.6.6 0 0 1 0 1L6 19a.6.6 0 0 1-1-.5Z"/>',
  play:'<path d="M7 4.8c0-.8.9-1.3 1.6-.9l11.2 7.2a1.1 1.1 0 0 1 0 1.8L8.6 20.1c-.7.4-1.6-.1-1.6-.9Z"/>',
  pause:'<rect x="6" y="4.5" width="4" height="15" rx="1"/><rect x="14" y="4.5" width="4" height="15" rx="1"/>',
  restart:'<path d="M3 10a9 9 0 1 1 2 8M3 4v6h6"/><path d="M12 8v4l3 2"/>',
  queue:'<path d="M3 6h17M3 12h9m-9 6h9"/><path d="M16 11v9l6-4.5Z" fill="currentColor"/>',
  repeat:'<path d="M3 12V9q0-4 4-4h12l-3-3m3 3-3 3M21 12v3q0 4-4 4H5l3 3m-3-3 3-3"/>',
  one:'<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M10 9v6m4-6v6"/>',
  flag:'<path d="M5 21V4c6-4 8 4 15 0v10c-7 4-9-4-15 0"/>',
  pen:'<path d="M4 16 16 4c2.7-2.7 6.7 1.3 4 4L8 20l-5 1 1-5Zm10-10 4 4M13 21h8"/>',
  shield:'<path d="m12 2 8 3v6c0 5-4.5 9-8 11-3.5-2-8-6-8-11V5Z"/><path d="m8.5 12 2.3 2.5 4.7-5"/>',
  check:'<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  save:'<path d="M6 18a5 5 0 0 1-.6-10 7 7 0 0 1 13.4.9A4.6 4.6 0 0 1 19 18"/><path d="m8 15 3 3 5-6"/>',
  search:'<circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5 5"/>',
  locate:'<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.5"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>',
  close:'<path d="m6 6 12 12M6 18 18 6"/>'
};
const icon = name => '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">'+paths[name]+'</svg>';
document.querySelectorAll('[data-i]').forEach(el=>{
  const holder = document.createElement('template');
  holder.innerHTML = icon(el.dataset.i);
  if (el.id) holder.content.firstChild.id = el.id;
  el.replaceWith(holder.content);
});
const clips = JSON.parse($('clips').textContent);
const byKey = new Map(clips.map((m,i)=>[m.key, Object.assign(m,{index:i, seconds:m.frames/30})]));
const server = document.documentElement.dataset.mode === 'server';
const format = 'xiaokeai-review-06';
const video=$('screen'), list=$('list');
const tags=['动作僵硬','节奏突兀','手势不清','穿模','重心不稳'];
const blank=()=>({seen:false,flagged:false,note:'',tags:[],atSec:0});
const empty=blank();
const records=new Map();
const read=m=>records.get(m.key)||empty;
let active=clips[0], filter='all', group='全部', query='', queue=[], currentRun=0;
let primed=true, dragging=false, continueAfterDrag=false, finishing=false, available=false;
let speed=1, mode='auto', undoAction=null, toastTimer, renderTimer, framePoll;
let allowWrites=true, sending=false, batch={}, nextKey=null, pendingRetry=null, queued=false;
const storageKey=format+'.data', prefKey=format+'.playback';
const fmt=n=>{const t=Math.max(0,Math.round((n||0)*10));return Math.floor(t/600)+':'+String(Math.floor(t/10)%60).padStart(2,'0')+'.'+t%10;};
const durationLabel=seconds=>(Math.round(seconds*10)/10).toFixed(1)+' 秒';
function showToast(msg,undo){
  clearTimeout(toastTimer);undoAction=undo;
  $('toast').querySelector('span').textContent=msg;
  $('toast').hidden=false;$('undo').hidden=!undo;
  toastTimer=setTimeout(()=>{$('toast').hidden=true;undoAction=null;},undo?4800:2600);
}
$('undo').onclick=()=>{const fn=undoAction;undoAction=null;$('toast').hidden=true;fn?.();};
function message(el,name,text){
  el.innerHTML=icon(name);el.append(document.createTextNode(text));
}
function saveLabel(text,err=false){
  $('saveState').classList.toggle('error',err);
  message($('saveState'),err?'info':server?'save':'check',text);
}
const savedText=server?'已保存到本机':'已存于当前浏览器';
function serial(m){
  const {seen,flagged,note,atSec,tags}=read(m);
  return {key:m.key,title:m.title,group:m.group,hash:m.hash,seen,flagged,atSec,note,tags};
}
function snapshot(onlyFlags){
  const entries={};
  for(const m of clips) if(onlyFlags?read(m).flagged:records.has(m.key))entries[m.key]=serial(m);
  return {format,current:active.key,scope:onlyFlags?'flagged':'all',entries};
}
function storeFile(){
  try{localStorage.setItem(storageKey,JSON.stringify(snapshot(false)));saveLabel(savedText);}
  catch{saveLabel('浏览器未保存，请导出备份',true);}
}
function persist(m,position=false){
  if(!allowWrites)return;
  if(!server){storeFile();return;}
  if(m)batch[m.key]=serial(m);
  if(position)nextKey=active.key;
  enqueue();
}
function enqueue(){
  if(queued)return;
  queued=true;
  queueMicrotask(()=>{queued=false;void flush();});
}
async function flush(){
  if(sending||(!Object.keys(batch).length&&!nextKey)||!allowWrites)return;
  sending=true;clearTimeout(pendingRetry);
  const entries=batch, current=nextKey;batch={};nextKey=null;
  try{
    const body=JSON.stringify({format,entries,...(current?{current}:{})});
    const response=await fetch('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body,
      signal:AbortSignal.timeout(5000)});
    if(!response.ok||!(await response.json()).saved)throw Error();
    saveLabel(savedText);
  }catch{
    batch={...entries,...batch};nextKey=nextKey||current;
    saveLabel('保存失败，正在重试，请先导出备份',true);
    pendingRetry=setTimeout(flush,1200);sending=false;return;
  }
  sending=false;void flush();
}
window.addEventListener('beforeunload',e=>{
  if(server&&(sending||nextKey||Object.keys(batch).length)){
    e.preventDefault();e.returnValue='';
  }
});
function restore(doc,merge){
  if(!doc||doc.format!==format||!doc.entries||typeof doc.entries!=='object'||Array.isArray(doc.entries))throw Error();
  const accepted=[];
  for(const [key,row] of Object.entries(doc.entries)){
    const m=byKey.get(key);
    if(!m||row.hash!==m.hash||row.key!==key||typeof row.note!=='string'||row.note.length>500||
       typeof row.seen!=='boolean'||typeof row.flagged!=='boolean'||!Number.isFinite(row.atSec)||
       row.atSec<0||row.atSec>m.seconds+.1||!Array.isArray(row.tags)||row.tags.some(t=>!tags.includes(t)))throw Error();
    const old=read(m);
    const next={seen:row.seen||(merge&&old.seen),flagged:row.flagged,atSec:row.atSec,note:row.note,tags:[...new Set(row.tags)]};
    if(merge&&old.flagged){
      next.flagged=true;next.atSec=old.atSec;next.tags=[...new Set([...old.tags,...next.tags])];
      next.note=old.note||next.note;
    }
    accepted.push([m,next]);
  }
  for(const [m,value] of accepted){
    records.set(m.key,value);
    if(merge&&server)batch[m.key]=serial(m);
  }
  if(merge){if(server)void flush();else storeFile();}
  return accepted.length;
}
function matches(m){
  if(group==='比心' ? (!m.heart||m.group==='坐姿备选') : group!=='全部'&&group!==m.group)return false;
  const r=read(m);
  return !query||[m.key,m.title,m.group,m.family,m.heart?'比心':'',r.note,...r.tags].join(' ').toLowerCase().includes(query);
}
function refreshQueue(){
  const filtered=clips.filter(matches);
  queue=filtered.filter(m=>filter==='all'||(filter==='unseen'?!read(m).seen:read(m).flagged));
  const seen=clips.filter(m=>read(m).seen).length;
  $('seenCount').textContent=seen;
  $('grandTotal').textContent='/ '+clips.length;
  $('overallProgress').value=seen;
  $('nAll').textContent=filtered.length;
  $('nUnseen').textContent=filtered.filter(m=>!read(m).seen).length;
  $('nFlagged').textContent=filtered.filter(m=>read(m).flagged).length;
  $('nFlagged').parentElement.classList.toggle('has',Number($('nFlagged').textContent)>0);
  document.querySelectorAll('[data-filter]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.filter===filter));
  document.querySelectorAll('[data-group]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.group===group));
  $('listCount').textContent=queue.length+' 段 · '+(queue.length?fmt(queue.reduce((v,m)=>v+m.seconds,0)).slice(0,-2):'0:00');
}
const nodes=new Map();
function rowFor(m){
  if(nodes.has(m.key))return nodes.get(m.key);
  const row=document.createElement('div');
  row.className='row';row.setAttribute('role','listitem');row.dataset.key=m.key;
  row.innerHTML='<button class="item"><span class="still"><img alt="" loading="lazy"></span><span class="copy"><strong></strong><span class="meta"></span></span></button><button class="row-flag">'+icon('flag')+'</button>';
  const item=row.querySelector('.item');
  item.querySelector('img').src=m.poster;
  item.querySelector('strong').textContent=m.title;
  item.setAttribute('aria-label','播放 '+m.key+' '+m.title);
  item.onclick=()=>select(m,true);
  row.querySelector('.row-flag').onclick=()=>toggleFlag(m);
  nodes.set(m.key,row);
  return row;
}
function decorate(m){
  const row=nodes.get(m.key);if(!row)return;
  const r=read(m);
  row.classList.toggle('current',m===active);
  row.classList.toggle('running',m===active&&!video.paused);
  row.querySelector('.item').setAttribute('aria-current',m===active?'true':'false');
  const flag=row.querySelector('.row-flag');
  flag.classList.toggle('active',r.flagged);
  flag.setAttribute('aria-pressed',r.flagged);
  flag.title=(r.flagged?'取消标记':'标记问题')+' · '+m.title;
  flag.setAttribute('aria-label',flag.title);
  const meta=row.querySelector('.meta');
  meta.textContent=m.key+'  ·  '+m.group+'  ·  '+durationLabel(m.seconds);
  if(r.seen)meta.insertAdjacentHTML('beforeend',icon('check'));
  row.title=r.flagged?['已标记 '+fmt(r.atSec),...r.tags,r.note].filter(Boolean).join(' · '):m.title;
}
function locate(){
  const row=nodes.get(active.key);if(!row||!row.isConnected)return;
  const a=row.getBoundingClientRect(),b=list.getBoundingClientRect();
  if(a.y<b.y||a.bottom>b.bottom)list.scrollTop+=a.y-b.y-(b.height-a.height)*.28;
}
function renderList(follow=false){
  clearTimeout(renderTimer);refreshQueue();
  const fragment=document.createDocumentFragment(),offset=list.scrollTop;
  for(const m of queue){const row=rowFor(m);decorate(m);fragment.append(row);}
  if(!queue.length){
    const div=document.createElement('div');div.className='empty';
    div.innerHTML=icon(filter==='flagged'?'flag':'search');
    const text=filter==='flagged'?'这里还没有标记的动作':filter==='unseen'&&!query?'这一组已经看完了':'没有匹配的动作';
    div.append(document.createTextNode(text));
    const reset=document.createElement('button');reset.textContent='显示全部动作';reset.onclick=resetFilters;div.append(reset);fragment.append(div);
  }
  list.replaceChildren(fragment);list.scrollTop=offset;
  if(follow)locate();
  nav();
}
function resetFilters(){
  filter='all';group='全部';query='';$('search').value='';
  renderList(true);
}
function applyFilter(){
  video.pause();hidePanel();renderList();
  if(queue.length&&!queue.includes(active))select(queue[0],false);
  list.scrollTop=0;locate();
}
$('locate').onclick=()=>{if(!queue.includes(active))resetFilters();locate();};
$('search').oninput=e=>{query=e.target.value.trim().toLowerCase();applyFilter();};
document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>{filter=b.dataset.filter;applyFilter();});
document.querySelectorAll('[data-group]').forEach(b=>b.onclick=()=>{group=b.dataset.group;applyFilter();});
function neighbor(step){
  if(step===1)return queue.find(m=>m.index>active.index);
  for(let i=queue.length-1;i>=0;--i)if(queue[i].index<active.index)return queue[i];
}
function nav(){
  $('fromStart').disabled=!queue.length;
  $('prev').disabled=!neighbor(-1);$('next').disabled=!neighbor(1);
}
function updateBar(){
  const r=read(active);
  const t=primed?0:Math.min(active.seconds,video.currentTime||0);
  $('elapsed').textContent=fmt(t);
  if(!dragging)$('seek').value=t;
  $('seek').style.setProperty('--p',Math.min(100,t/active.seconds*100)+'%');
  $('marker').hidden=!r.flagged;
  if(r.flagged){
    $('marker').style.left='clamp(12px,'+100*r.atSec/active.seconds+'%,calc(100% - 12px))';
    $('marker').title='标记于 '+fmt(r.atSec)+'，点击跳转';
  }
}
function animate(){
  updateBar();
  if(!video.paused)framePoll=requestAnimationFrame(animate);
}
function reflectPlayer(){
  $('play').innerHTML=icon(video.paused?'play':'pause');
  $('play').setAttribute('aria-label',video.paused?'播放':'暂停');
  $('play').title=(video.paused?'播放':'暂停')+'（空格）';
  decorate(active);
  cancelAnimationFrame(framePoll);animate();
}
function hidePanel(){finishing=false;$('statusPanel').hidden=true;}
function panel(title,description,label,handler){
  $('statusTitle').textContent=title;$('statusText').textContent=description;
  $('statusAction').textContent=label;$('statusAction').onclick=handler;
  $('statusPanel').hidden=false;
}
function jump(t){
  hidePanel();primed=false;
  video.currentTime=Math.max(0,Math.min(t,active.seconds-.001));updateBar();
}
function start(){
  if(!available)return;
  if(finishing){$('statusAction').click();return;}
  if(primed||video.ended||video.error){if(video.error)video.load();jump(0);}
  hidePanel();
  video.playbackRate=speed;
  const token=currentRun;
  video.play().catch(error=>{
    if(token!==currentRun||error.name==='AbortError'||video.error)return;
    showToast('播放被浏览器暂停，请再点击一次播放');
  });
}
function toggle(){if(video.paused)start();else video.pause();}
function select(m,autoplay,remember=true){
  if(!m)return;
  const previous=active;
  ++currentRun;video.pause();active=m;hidePanel();
  $('direction').hidden=true;$('about').setAttribute('aria-expanded','false');
  $('clipId').textContent=m.key;
  $('clipType').textContent=m.group+(m.family!==m.group?' · '+m.family:'');
  $('clipTitle').textContent=m.title;$('trial').hidden=m.action!=='支撑试验';
  $('direction').textContent=m.action+' · '+m.titleHint;
  $('duration').textContent=fmt(m.seconds);$('seek').max=m.seconds;
  video.setAttribute('aria-label',m.title+'，点击播放或暂停');
  video.poster=m.poster;
  video.src=m.src;video.defaultPlaybackRate=speed;video.playbackRate=speed;
  primed=!autoplay;
  // Use a full-resolution representative frame when waiting for the first play.
  video.load();
  if(remember)persist(null,true);
  decorate(previous);decorate(active);reflectPlayer();feedback();nav();locate();
  if(autoplay)start();
}
function move(step){
  const m=neighbor(step);if(m)select(m,true);
}
video.onloadedmetadata=()=>{
  if(primed)video.currentTime=active.peak/30;
  video.playbackRate=speed;updateBar();
};
video.onerror=()=>{
  if(!video.error)return;
  panel('这段视频无法播放','请检查预览文件是否齐全。未更改原动作或审片标记。','重新加载',()=>select(active,true));
};
video.onplay=reflectPlayer;video.onpause=reflectPlayer;video.onseeked=updateBar;
video.onended=()=>{
  if(primed||!video.ended)return;
  const r=read(active);
  if(!r.seen){
    records.set(active.key,{...r,seen:true});persist(active);
    if(filter==='unseen')renderList();else{refreshQueue();decorate(active);nav();}
  }
  if(mode==='repeat'){jump(0);start();return;}
  if(mode==='one')return;
  const next=neighbor(1);
  if(next){select(next,true);return;}
  finishing=true;
  const count=clips.filter(m=>read(m).flagged).length;
  panel('本轮已播完','已看 '+recordsSeen()+' / '+clips.length+' 段，共标记 '+count+' 段',
        queue.length?'从列表开头播放':'查看全部动作',()=>{if(!queue.length)resetFilters();select(queue[0],true);});
};
const recordsSeen=()=>clips.filter(m=>read(m).seen).length;
$('play').onclick=toggle;video.onclick=toggle;
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);
$('restart').onclick=()=>{jump(0);start();};
$('marker').innerHTML=icon('flag');
$('marker').onclick=()=>{video.pause();jump(read(active).atSec);};
$('seek').onpointerdown=()=>{dragging=true;continueAfterDrag=!video.paused;video.pause();};
$('seek').oninput=e=>jump(Number(e.target.value));
function releaseDrag(){
  if(!dragging)return;dragging=false;
  if(continueAfterDrag)start();
}
window.addEventListener('pointerup',releaseDrag);
window.addEventListener('pointercancel',releaseDrag);
$('about').onclick=()=>{const d=$('direction');d.hidden=!d.hidden;$('about').setAttribute('aria-expanded',!d.hidden);};
$('expand').onclick=async()=>{
  try{if(document.fullscreenElement)await document.exitFullscreen();else await $('viewer').requestFullscreen();}
  catch{showToast('当前浏览器未允许全屏');}
};
document.addEventListener('fullscreenchange',()=>{$('expand').innerHTML=icon(document.fullscreenElement?'contract':'expand');});
function preferences(){
  speed=Number($('speed').value);mode=$('mode').value;
  video.defaultPlaybackRate=speed;video.playbackRate=speed;
  $('modeIcon').innerHTML=paths[mode==='auto'?'queue':mode];
  try{localStorage.setItem(prefKey,JSON.stringify({mode,speed}));}catch{}
}
$('speed').onchange=$('mode').onchange=e=>{preferences();e.target.blur();};
$('fromStart').onclick=()=>{
  $('mode').value='auto';preferences();select(queue[0],true);
  if(matchMedia('(max-width:960px)').matches)$('viewer').scrollIntoView({block:'start'});
};
function feedback(){
  const r=read(active);
  for(const id of ['flag','fullscreenFlag']){
    $(id).classList.toggle('active',r.flagged);$(id).setAttribute('aria-pressed',r.flagged);
    $(id).querySelector('span').textContent=r.flagged?'已标记':'标记问题';
    $(id).title=r.flagged?'已标记 '+fmt(r.atSec)+'，再次点击可取消':'标记问题并暂停（F）';
  }
  if($('note').value!==r.note)$('note').value=r.note;
  $('tags').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',r.tags.includes(b.textContent)));
  updateBar();
}
function flagTime(m){
  return m===active&&!primed?Math.round(Math.min(m.seconds,video.currentTime||0)*1000)/1000:m.peak/30;
}
function changeRecord(m,row){
  records.set(m.key,row);persist(m);
  if(m===active)feedback();
  if(query||filter==='flagged')renderList();else{decorate(m);refreshQueue();nav();}
}
function mark(m,fields={}){
  if(m===active){
    video.pause();hidePanel();
    if(primed)jump(m.peak/30);
  }
  const r=read(m);
  changeRecord(m,{...r,flagged:true,atSec:r.flagged?r.atSec:flagTime(m),...fields});
}
function toggleFlag(m){
  const r=read(m);
  if(r.flagged){
    changeRecord(m,{...blank(),seen:r.seen});
    showToast('已取消 '+m.key+' 的标记',()=>changeRecord(m,{...r,seen:r.seen||read(m).seen}));
  }else{
    mark(m);
    if(active!==m)showToast('已标记 '+m.key+' '+m.title);
  }
}
$('flag').onclick=()=>toggleFlag(active);$('fullscreenFlag').onclick=$('flag').onclick;
for(const name of tags){
  const button=document.createElement('button');
  button.textContent=name;button.title='标记'+name;
  button.onclick=()=>{
    const a=read(active).tags;
    mark(active,{tags:a.includes(name)?a.filter(t=>t!==name):[...a,name]});
  };
  $('tags').append(button);
}
$('note').onfocus=()=>video.pause();
$('note').oninput=e=>mark(active,{note:e.target.value});
$('note').onkeydown=e=>{
  if(e.key==='Enter'&&!e.isComposing){e.preventDefault();$('note').blur();move(1);}
};
function download(name,content,mimeType){
  const a=document.createElement('a'),url=URL.createObjectURL(new Blob([content],{type:mimeType}));
  a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function exportRecords(kind){
  const doc=snapshot(kind!=='all'), rows=Object.values(doc.entries);
  const suffix=new Date().toISOString().replace(/[-:]/g,'').slice(0,15);
  if(kind==='txt'){
    const lines=rows.map(r=>[r.key,r.title,r.group,fmt(r.atSec),r.tags.join('、'),r.note].filter(Boolean).join('  ·  '));
    download('动作问题-06-'+suffix+'.txt','\ufeff小可爱 06　共 '+rows.length+' 个标记\r\n\r\n'+lines.join('\r\n'),'text/plain;charset=utf-8');
  }else{
    download((kind==='all'?'审片进度':'动作标记')+'-06-'+suffix+'.json',JSON.stringify(doc,null,2),'application/json');
  }
  showToast(kind==='all'?'已导出进度备份':'已导出 '+rows.length+' 个标记');
}
$('export').onclick=()=>exportRecords('flags');
$('txtExport').onclick=()=>exportRecords('txt');
$('backup').onclick=()=>exportRecords('all');
$('import').onclick=()=>{video.pause();$('importFile').click();};
$('importFile').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file)return;
  try{
    if(file.size>1024*1024)throw Error();
    const doc=JSON.parse(await file.text());
    const count=restore(doc,true);
    renderList(true);feedback();showToast('已合并 '+count+' 条记录，保留本地已有备注');
  }catch{showToast('文件无法识别，请选择第六版导出的 JSON');}
};
function menu(open){
  $('menu').hidden=!open;$('more').setAttribute('aria-expanded',open);
}
$('more').onclick=()=>menu($('menu').hidden);
document.addEventListener('click',e=>{
  if(!e.target.closest('#more'))menu(false);
  if(!e.target.closest('.details')){$('direction').hidden=true;$('about').setAttribute('aria-expanded','false');}
});
$('storageInfo').textContent=server?'标记和进度保存到本机的“审片记录”目录。导出标记可得到问题清单，导出全部进度便于迁移。':'当前为离线文件模式，标记只保存在这个浏览器中。清理浏览器数据或换电脑前，请备份全部进度。';
$('instructions').onclick=$('help').onclick=()=>{video.pause();$('guide').showModal();};
$('closeGuide').onclick=()=>$('guide').close();
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    menu(false);$('direction').hidden=true;$('about').setAttribute('aria-expanded','false');return;
  }
  if(!available||e.ctrlKey||e.metaKey||e.altKey||e.isComposing||$('guide').open||!$('menu').hidden)return;
  if(e.target.matches('input:not([type=range]),textarea,select,[contenteditable]'))return;
  if((e.key==='ArrowRight'||e.key==='ArrowLeft')&&e.target===$('seek'))return;
  const action={Space:toggle,KeyF:()=>toggleFlag(active),ArrowRight:()=>move(1),ArrowLeft:()=>move(-1),KeyR:()=>$('restart').click()}[e.code];
  if(!action)return;
  e.preventDefault();if(!e.repeat)action();
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)video.pause();});
async function init(){
  document.querySelector('main').inert=true;
  let startId='001';
  try{
    let data;
    if(server){
      const response=await fetch('/api/review',{cache:'no-store'});
      if(!response.ok)throw Error();
      data=await response.json();
    }else data=JSON.parse(localStorage.getItem(storageKey)||'null');
    if(data){restore(data,false);startId=data.current;}
    saveLabel(savedText);
  }catch{
    allowWrites=false;saveLabel('未加载本地记录，请导出后备份',true);
  }
  try{
    const pref=JSON.parse(localStorage.getItem(prefKey)||'{}');
    if(['auto','one','repeat'].includes(pref.mode))$('mode').value=pref.mode;
    if([.5,.75,1,1.25,1.5,2].includes(pref.speed))$('speed').value=String(pref.speed);
  }catch{}
  preferences();
  active=byKey.get(startId)||clips[0];
  renderList();
  available=true;document.querySelector('main').inert=false;
  select(active,false,false);
}
void init();
})();
