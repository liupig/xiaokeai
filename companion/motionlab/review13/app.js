'use strict';
const $=id=>document.getElementById(id), film=$('film'), server=document.documentElement.dataset.mode==='server';
const format='xiaokeai-dance-13', pad=n=>String(n).padStart(2,'0');
const time=s=>pad(Math.floor(s/60))+':'+pad(Math.floor(s)%60)+'.'+Math.floor((s+.00001)*10)%10;
const el=(tag,txt,cls)=>{const b=document.createElement(tag);b.textContent=txt;b.className=cls||'';return b};
let doc={format,entries:{},current:'001'}, cur, angle='front', phase=0, generation=0, chain=Promise.resolve(), dirty=false, revision=0,ready=false;
let loopPart=0;
const drafts={}, q=new URLSearchParams(location.search);
const state=()=>doc.entries[cur.key]||{marks:[],seen:false,flagged:false};
const frame=()=>Math.max(0,Math.min(cur.frames-1,Math.floor(film.currentTime*30+.001)));
const sectionTime=i=>i<1?0:i>=cur.sections.length?cur.frames/30:cur.pickup/30+cur.sections[i][0]*60/cur.bpm;
const partAt=s=>cur.sections.reduce((n,_,i)=>s+.0001>=sectionTime(i)?i:n,0);
function status(msg,err=false){$('status').textContent=msg;$('status').classList.toggle('error',err)}
async function read(){
 try{
  let data;
  if(server){const res=await fetch('/api/review',{cache:'no-store'});if(!res.ok)throw Error();data=await res.json()}
  else data=JSON.parse(localStorage.getItem(format)||'null');
  if(data){if(data.format!==format||!data.entries)throw Error();doc=data}
  ready=true;status(server?'独立保存到本机':'离线 · 存在此浏览器');
 }catch{status('读取失败，点击重试',true)}
}
const pending=new Map();
function save(){
 if(!ready)return;
 dirty=true;status('保存中…');const n=++revision;
 const key=cur.key;if(doc.entries[key])pending.set(key,doc.entries[key]);
 const full=JSON.stringify(doc);
 chain=chain.then(async()=>{
  const sent=new Map(pending);
  if(server){
   const data=JSON.stringify({format,current:key,entries:Object.fromEntries(sent)});
   const res=await fetch('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body:data,keepalive:new Blob([data]).size<60000});
   if(!res.ok)throw Error()
  }else localStorage.setItem(format,full);
  for(const [k,value] of sent)if(pending.get(k)===value)pending.delete(k);
  if(n===revision){dirty=false;status(server?'已保存到本机':'已保存在此浏览器')}
 }).catch(()=>status('保存失败，点击重试',true))
}
$('status').onclick=()=>{if(!ready)location.reload();else if(dirty)save()};
window.addEventListener('beforeunload',e=>{if(dirty||$('note').value.trim()||Object.values(drafts).some(x=>x?.trim())){e.preventDefault();e.returnValue=''}});
function amend(changes){
 if(!ready)return;
 let item={...state(),...changes};
 Object.assign(item,{key:cur.key,hash:cur.hash,title:cur.name,group:cur.group,atSec:frame()/30,note:'',tags:[...new Set(item.marks.map(m=>m.tag))]});
 doc.entries[cur.key]=item;doc.current=cur.key;redraw();save()
}
function redraw(){
 const r=state(),list=$('marks');list.replaceChildren();
 $('good').classList.toggle('active',r.seen&&!r.flagged);$('bad').classList.toggle('active',r.flagged);
 for(const x of ['good','bad','mark'])$(x).disabled=!ready;
 document.querySelectorAll('#rail b').forEach(x=>x.remove());
 for(const [i,m] of r.marks.entries()){
   const tick=el('b','');tick.style.left=(100*m.frame/cur.frames)+'%';$('rail').append(tick);
   const row=el('div','','mark'), go=el('button',time(m.frame/30)+' · '+(m.angle==='side'?'侧面':'正面')+' · '+m.tag+(m.note?'　'+m.note:''));
   go.onclick=()=>{film.pause();if(angle!==m.angle)loadFilm(m.angle,m.frame/30,false);else jump(m.frame/30)};
   const del=el('button','×');del.title='移除此条标记';del.onclick=()=>amend({marks:r.marks.filter((_,j)=>j!==i)});
   row.append(go,del);list.append(row)
 }
 if(!r.marks.length)list.append(el('div','可多次标记，点击记录回到当时的视角和帧。','empty'));
 rows.forEach((x,i)=>{const item=doc.entries[x.key], tile=$('tiles').children[i];tile.classList.toggle('active',cur.id===x.id);tile.querySelector('.state').textContent=item?.flagged?'待调':item?.seen?'认可':item?.marks?.length?item.marks.length+' 处':''})
}
function select(id,autoplay=true){
 if(cur)drafts[cur.key]=$('note').value;
 cur=rows.find(x=>x.id===id)||rows[0];$('note').value=drafts[cur.key]||'';delete drafts[cur.key];
 document.body.style.setProperty('--stage',['#f6e9ef','#e2f1f2','#e6e8f9'][cur.id-1]);
 $('title').textContent=cur.name;$('meta').textContent=cur.bpm+' BPM　·　'+cur.beats+' 拍';
 $('idea').textContent=cur.idea;$('duration').textContent=time(cur.frames/30);$('seek').max=cur.frames-1;
 $('motion').href=cur.file;$('phases').replaceChildren();
 cur.sections.forEach((s,i)=>{let b=el('button',s[1]);b.title=s[2];b.onclick=()=>{jump(sectionTime(i));loopPart=i};$('phases').append(b)});
 if(server)history.replaceState({},'','?v=13&id='+cur.id);
 redraw();loadFilm(angle,0,autoplay)
}
function play(){film.play().catch(e=>{if(e.name!=='AbortError'&&e.name!=='NotAllowedError')$('error').textContent='无法播放，请在支持 H.264 的浏览器中打开。'})}
function loadFilm(a,s,autoplay){
 const n=++generation;angle=a;loopPart=partAt(s);
 film.pause();$('error').textContent='';
 for(const name of ['front','side'])$(name).classList.toggle('active',name===angle);
 film.onloadedmetadata=()=>{if(n!==generation)return;film.playbackRate=+$('rate').value;jump(s);if(autoplay)play()};
 film.src=angle==='front'?cur.src:cur.alt;film.load()
}
function jump(s){
 const sec=Math.max(0,Math.min((cur.frames-1)/30,s));
 loopPart=partAt(sec);film.currentTime=sec;update()
}
function update(){
 if(!cur)return;
 const now=film.currentTime;
 const b=Math.min(cur.beats-1,Math.floor((now-cur.pickup/30)*cur.bpm/60+.0001));
 $('count').textContent=b<0?'起势':pad(b+1)+' / '+cur.beats+' 拍';
 Array.from($('dots').children).forEach((e,i)=>e.classList.toggle('on',i===b%8));
 $('seek').value=frame();$('clock').textContent=time(now);
 phase=partAt(now);$('hint').textContent='第 '+(cur.sections[phase][0]+1)+' 拍起　'+cur.sections[phase][2];
 Array.from($('phases').children).forEach((e,i)=>e.classList.toggle('active',i===phase))
}
let painted=-1;
function tick(){
 if(cur&&film.readyState>=2){
  if(!film.paused&&$('loop').value==='part'&&film.currentTime>=sectionTime(loopPart+1)-.005&&!film.seeking)jump(sectionTime(loopPart));
  const now=frame();if(painted!==now){update();painted=now}
 }
 requestAnimationFrame(tick)
}
$('loop').onchange=()=>loopPart=phase;
film.onended=()=>{const mode=$('loop').value;if(mode==='stop')return;if(mode==='all')select(cur.id%rows.length+1);else{jump(mode==='part'?sectionTime(loopPart):0);play()}};
film.onplay=()=>$('play').textContent='暂停';film.onpause=()=>$('play').textContent='播放';
film.onerror=()=>$('error').textContent='未能读取预览，请检查审片素材和本地服务。';
film.onclick=$('play').onclick=()=>film.paused?play():film.pause();
$('sound').onclick=()=>{film.muted=!film.muted;$('sound').textContent=film.muted?'开声音':'静音';if(!film.muted)play()};
$('prev').onclick=()=>select((cur.id+rows.length-2)%rows.length+1);
$('next').onclick=()=>select(cur.id%rows.length+1);
$('rate').onchange=()=>film.playbackRate=+$('rate').value;
$('seek').oninput=()=>{film.pause();jump(+$('seek').value/30)};
for(const a of ['front','side'])$(a).onclick=()=>{if(angle!==a)loadFilm(a,film.currentTime,!film.paused)};
$('zoom').onclick=()=>{$('zoom').textContent=document.body.classList.toggle('zoom')?'看全身':'看手部'};
$('note').onfocus=$('tag').onfocus=()=>film.pause();
$('note').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('mark').click()};
$('mark').onclick=()=>{
 film.pause();const tag=$('tag').value,marks=[...state().marks];if(marks.length>=100){status('单支最多记录 100 处',true);return}
 marks.push({frame:frame(),tag,note:$('note').value.trim(),angle});marks.sort((a,b)=>a.frame-b.frame);
 amend({marks,...(tag==='喜欢'?{}:{seen:true,flagged:true})});$('note').value=''
};
$('good').onclick=()=>amend({seen:!(state().seen&&!state().flagged),flagged:false});
$('bad').onclick=()=>amend({seen:!state().flagged,flagged:!state().flagged});
$('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'})),a=el('a','');a.href=url;a.download='短舞标注-13.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1500)};
window.addEventListener('keydown',e=>{
 if(!cur||e.target.matches('input:not([type=range]),select,textarea')||e.ctrlKey||e.metaKey||e.altKey)return;
 if(e.code==='Space'){e.preventDefault();$('play').click()}
 if(['ArrowLeft','ArrowRight','Comma','Period'].includes(e.code)){e.preventDefault();film.pause();jump((frame()+(['ArrowLeft','Comma'].includes(e.code)?-1:1))/30)}
});
for(let i=0;i<8;i++)$('dots').append(el('i',''));
for(const r of rows){
 const b=el('button','','tile'),img=document.createElement('img');img.src=r.thumb;img.alt='';
 b.append(img,el('span',pad(r.id),'num'),el('span','','state'),el('b',r.name),el('small',r.style+' · '+Math.round(r.frames/30)+'s'));
 b.onclick=()=>select(r.id);$('tiles').append(b)
}
read().then(()=>{select(+(q.get('id')||doc.current));tick()})
