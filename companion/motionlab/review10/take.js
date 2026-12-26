function setupTake(m){
  document.querySelector('.take-label:not(.new)').textContent=m.ver+'　修订前';
  $('detail').textContent=m.back?'背面近景':'近景';
  $('natural').hidden=!m.back;
  if(m.back)$('rearImage').src=m.natural;
}
$('natural').onclick=()=>{video.pause();$('rearShot').showModal();};
$('closeRear').onclick=()=>$('rearShot').close();
$('rearShot').onclick=e=>{if(e.target===$('rearShot'))$('rearShot').close()};
