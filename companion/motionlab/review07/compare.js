function viewDetail(on){
  $('pair').classList.toggle('detail',on);
  $('detail').setAttribute('aria-pressed',on);
  $('wide').setAttribute('aria-pressed',!on);
}
$('detail').onclick=()=>viewDetail(true);
$('wide').onclick=()=>viewDetail(false);
$('at06').onclick=()=>{video.pause();jump(active.at06);};
$('pose').onclick=()=>{video.pause();viewDetail(true);jump(active.peak/30);};
function groupMatches(m){
  if(group==='全部')return true;
  if(group==='盘腿')return m.floor;
  if(group==='坐姿备选')return m.key.startsWith('S');
  if(group==='指尖心')return m.small;
  return m.id===209||m.id===215;
}
viewDetail(true);
