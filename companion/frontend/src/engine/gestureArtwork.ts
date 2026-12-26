/** Original enamel, textile and dial artwork. Draw once when a prop is first used. */
import * as THREE from 'three';

type Pen = CanvasRenderingContext2D;
const full = Math.PI * 2;
const cream = '#fff4d6', gilt = '#f4ce90';

export function printMap(width: number, height: number, draw: (c: Pen) => void) {
  // The motion sampler and unit tests can also create rigs outside a browser.
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const c = canvas.getContext('2d');
  if (!c) return null;
  draw(c);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 4;
  return map;
}

function gradient(c: Pen, height: number, ...colors: string[]) {
  const fill = c.createLinearGradient(0, 0, 0, height);
  colors.forEach((color,i) => fill.addColorStop(i/(colors.length-1), color));
  c.fillStyle = fill;
  c.fillRect(0,0,c.canvas.width,height);
}

function spot(c: Pen, x: number, y: number, r: number, color: string) {
  c.fillStyle = color;
  c.beginPath();
  c.arc(x,y,r,0,full);
  c.fill();
}

function star(c: Pen, x: number, y: number, size: number, color = cream) {
  c.save();
  c.translate(x,y);
  c.fillStyle = color;
  c.beginPath();
  c.moveTo(0,-size);
  for (let i=0;i<4;i++) {
    c.quadraticCurveTo(0,0,size,0);
    c.rotate(Math.PI/2);
  }
  c.fill();
  c.restore();
}

function moon(c: Pen, x: number, y: number, radius: number) {
  c.save();
  c.translate(x,y);
  c.rotate(-.45);
  c.fillStyle=cream;
  c.beginPath();
  c.arc(0,0,radius,-Math.PI*.38,Math.PI*.38,true);
  c.arc(radius*.53,0,radius*.944,Math.PI*.555,-Math.PI*.555,false);
  c.closePath();
  c.fill();
  c.restore();
  star(c,x+radius*.35,y-radius*.21,radius*.35);
}

// Paths close seamlessly around the porcelain. Two repeats put a crest on
// either side of the cup, so a left- or right-handed grip shows the motif.
function tide(c: Pen, w: number, h: number, repeats: number) {
  const palette=['#b5e9ed','#78ccda','#4c9ec2','#2b719e','#204a77','#173558'];
  palette.forEach((color,i) => {
    const surface=(x:number) => {
      const u=x/w*full*repeats;
      return h*(.60+i*.066+.078*Math.sin(u+.38*i)+.030*Math.sin(2*u-i*.38));
    };
    c.beginPath();
    for(let x=0;x<=w;x+=2)c.lineTo(x,surface(x));
    c.strokeStyle=i%2===0 ? cream : gilt;
    c.lineWidth=i%2===0 ? 5 : 9;
    c.stroke();
    c.lineTo(w,h);c.lineTo(0,h);c.closePath();
    c.fillStyle=color;c.fill();
    for(let j=0;j<44*repeats;j++){
      const x=w*((j*71+i*11)%(44*repeats))/(44*repeats);
      spot(c,x,surface(x)+h*(.012+.021*(.5+.5*Math.sin(j*3.7))),1+(j%4)*.44,cream);
    }
  });
}

export function porcelain(c: Pen) {
  gradient(c,512,'#fffef3','#fcf5e6','#e3f3f2');
  tide(c,1024,512,3);
  for(let i=0;i<=4;i++){
    const x=i*256;
    c.strokeStyle='#c09151'; c.lineWidth=2.3;
    c.beginPath();c.arc(x,172,67,0,full);c.stroke();
    c.beginPath();c.arc(x,172,59,0,full);c.stroke();
    spot(c,x,172,54,'#295a84');
    moon(c,x,172,33);
    for(const s of [-1,1]){
      star(c,x+s*95,172,15,'#bd8c4a');
      spot(c,x+s*79,172,3,'#bd8c4a');
    }
  }
  for(const i of [26,36,472]){
    c.fillStyle='#bf924e';c.fillRect(0,i,1024,3);
  }
}

export function casePrint(c: Pen) {
  gradient(c,1024,'#234878','#4486ab','#93d0d5','#edf7eb');
  for(let i=0;i<95;i++){
    const x=(i*197)%512,y=(i*i*41+51*i+13)%525;
    spot(c,x,y,i%3+.5,'#f6f5df');
  }
  moon(c,301,375,95);
  for(const [x,y,s] of [[399,289,23],[374,409,15],[207,497,16],[97,431,26],[465,145,13]])star(c,x,y,s);
  tide(c,512,1024,1);
}

export function screen(c: Pen) {
  gradient(c,1024,'#112543','#306192','#6dbac6','#f6d9a4');
  for(let i=0;i<74;i++)spot(c,(i*179)%512,(i*i*37+70)%565,1+i%2,'#cfeff4');
  tide(c,512,1024,1);
  c.fillStyle='#fffdfa';c.textAlign='center';
  c.font='500 100px "Segoe UI", sans-serif';c.fillText('10:08',256,272);
  moon(c,254,420,50);
  c.fillStyle='#f3f7fa';
  c.beginPath();c.roundRect(167,985,178,7,4);c.fill();
  for(let i=0;i<4;i++)c.fillRect(374+i*9,60-i*5,6,6+i*5);
  c.beginPath();c.roundRect(423,47,36,17,5);c.fill();c.fillRect(461,52,3,7);
}

export function dial(c: Pen) {
  const light=c.createRadialGradient(188,110,24,256,256,273);
  light.addColorStop(0,'#3b8da4');light.addColorStop(.7,'#1c496e');light.addColorStop(1,'#091d37');
  c.fillStyle=light;c.fillRect(0,0,512,512);
  c.translate(256,256);
  for(let i=0;i<180;i++){
    c.fillStyle=i%2 ? '#a4e8fa0f':'#0005170a';
    c.beginPath();c.moveTo(0,0);c.lineTo(-1,-256);c.lineTo(3,-256);c.fill();
    c.rotate(full/180);
  }
  c.strokeStyle=gilt;
  for(const r of [240,209]){
    c.lineWidth=1.7;c.beginPath();c.arc(0,0,r,0,full);c.stroke();
  }
  for(let i=0;i<60;i++){
    const major=i%5===0;
    c.fillStyle=major?cream:'#a5c9d8';
    c.fillRect(major?-4:-1.6,-234,major?8:3.2,major?20:10);
    if(major && i%15!==0){
      c.fillStyle=gilt;c.fillRect(-6,-198,12,32);
      c.fillStyle=cream;c.fillRect(-4,-195,5,27);
    }
    c.rotate(full/60);
  }
  c.textAlign='center';c.textBaseline='middle';c.fillStyle=cream;
  c.font='bold 56px Georgia, serif';
  for(const [n,x,y] of [[12,0,-166],[3,168,0],[6,0,169],[9,-168,0]])c.fillText(String(n),x,y);
  moon(c,0,93,31);
  star(c,-38,89,7);star(c,39,80,10);
  star(c,0,-95,16,gilt);
}

export function tea(c: Pen) {
  const light=c.createRadialGradient(110,98,8,128,128,129);
  light.addColorStop(0,'#e6a860');light.addColorStop(.78,'#ac5828');light.addColorStop(.99,'#512819');
  c.fillStyle=light;c.fillRect(0,0,256,256);
  c.lineCap='round';c.strokeStyle='#ffdaa0';c.lineWidth=3;
  c.beginPath();c.arc(128,128,116,3.6,4.9);c.stroke();
  for(let i=0;i<25;i++){
    const a=i*.049-.52,r=111+6*Math.sin(81*i);
    spot(c,128+r*Math.cos(a),128+r*Math.sin(a),1.2+i%4*.6,'#f7cf8a');
  }
}

export function textile(c: Pen) {
  gradient(c,256,'#25527c','#598ca5','#386486','#173555');
  for(let y=0;y<256;y+=3)for(let x=0;x<1024;x+=3){
    c.fillStyle=(x+y)%2 ? '#dafffc15' : '#0716370f';
    c.fillRect(x,y,2,2);
  }
  for(let i=0;i<16;i++){
    c.save();c.translate(32+64*i,131);
    c.strokeStyle='#d1e4d83d';c.lineWidth=1.6;
    c.beginPath();c.moveTo(0,-70);c.lineTo(32,0);c.lineTo(0,70);c.lineTo(-32,0);c.closePath();c.stroke();
    star(c,0,0,9,'#cde8e2b3');c.restore();
  }
  c.strokeStyle='#d7e5ddba';c.setLineDash([5,4]);c.lineWidth=2;
  for(const y of [47,211]){c.beginPath();c.moveTo(0,y);c.lineTo(1024,y);c.stroke()}
}

export function cushion(c: Pen) {
  const dye=c.createRadialGradient(233,224,45,256,256,256);
  dye.addColorStop(0,'#54839b');dye.addColorStop(.77,'#52869e');
  dye.addColorStop(.855,'#3d637e');dye.addColorStop(.9,'#51829c');dye.addColorStop(1,'#315374');
  c.fillStyle=dye;c.fillRect(0,0,512,512);
  c.translate(256,256);
  for(let i=0;i<16;i++){
    c.strokeStyle='#28486550';c.lineWidth=2;
    c.beginPath();c.moveTo(0,-255);c.lineTo(0,-215);c.stroke();
    c.rotate(full/16);
  }
  c.setLineDash([5,4]);c.strokeStyle='#caece1b0';c.lineWidth=1.45;
  c.beginPath();c.arc(0,0,214,0,full);c.stroke();
}
