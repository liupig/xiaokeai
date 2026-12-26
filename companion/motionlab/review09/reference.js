const leftLabel=document.querySelector('.take-label:not(.new)');
const rightLabel=document.querySelector('.take-label.new');
function showSides(m){
  leftLabel.textContent='08　'+(m.beforeSide||'上次试播');
  rightLabel.textContent='09　'+(m.afterSide||'本次修订');
  $('refTitle').textContent=m.floor?'默认动作 · 盘腿坐下 姿势':'默认动作 · 比心姿势';
  $('refCaption').textContent=m.floor?'原库里是静态坐姿。观察它把膝盖收向身体、一脚内收、另一脚靠前的落点。':
    '原库里这条是双手比心，套到当前模型上双手会分开。单手指尖心是另外编排的动作。';
  $('refFrame').src=$(m.floor?'floorSample':'heartSample').src;
}
$('showRef').onclick=()=>{video.pause();$('refDialog').showModal()};
$('hideRef').onclick=()=>$('refDialog').close();
$('refDialog').onclick=e=>{if(e.target===$('refDialog'))$('refDialog').close()};
