/** Accessories are modelled in millimetres, baked to metres at the rig anchor.
 * Combine static details by finish so that e.g. all studs cost one draw call. */
import * as T from 'three';
import { mergeBufferGeometries } from 'three-stdlib';
import { casePrint, cushion, dial, porcelain, printMap, screen, tea, textile } from './gestureArtwork';

type Finish = T.MeshStandardMaterial;
const tau = Math.PI * 2;
const gold = 0xedb86d, blue = 0x20395b, pearl = 0xfff6de;
function finish(color: number, roughness = .44, metalness = .05, map: T.Texture|null = null) {
  return new T.MeshStandardMaterial({color:map ? 0xffffff : color, roughness, metalness, map});
}
function polished() {
  return finish(gold,.24,.38);
}

class Bench {
  private batches = new Map<Finish,T.BufferGeometry[]>();

  add(m: Finish, geo: T.BufferGeometry, x=0,y=0,z=0) {
    const list=this.batches.get(m) ?? [];
    list.push(geo.translate(x,y,z));
    this.batches.set(m,list);
  }

  turn(m: Finish, points: number[][], segments=64, flutes=0, depth=0) {
    const profile=points.map(([r,y])=>new T.Vector2(r,y));
    const geo=new T.LatheGeometry(profile,segments,Math.PI);
    const {position,uv}=geo.attributes;
    const low=points[0][1], high=points[points.length-1][1];
    for(let i=0;i<position.count;i++){
      const y=position.getY(i);
      if(m.map)uv.setY(i,(y-low)/(high-low));
      if(flutes){
        const t=(y-low)/(high-low);
        const radius=Math.hypot(position.getX(i),position.getZ(i));
        const r=1-depth*Math.sin(t*Math.PI)*(.5+.5*Math.cos(tau*flutes*uv.getX(i)))/Math.max(1,radius);
        position.setXYZ(i,r*position.getX(i),y,r*position.getZ(i));
      }
    }
    if(flutes)geo.computeVertexNormals();
    this.add(m,geo);
  }

  bead(m: Finish, r: number, tube: number, y: number) {
    this.add(m,new T.TorusGeometry(r,tube,8,72).rotateX(Math.PI/2),0,y);
  }

  bezel(m: Finish, r: number, tube: number, x: number, y: number, z:number) {
    this.add(m,new T.TorusGeometry(r,tube,8,56),x,y,z);
  }

  button(m: Finish, r:number, h:number, x:number, y:number, z:number) {
    this.add(m,new T.CylinderGeometry(r,r,h,48).rotateX(Math.PI/2),x,y,z);
  }

  // A large corner radius in plan, with an independent small edge bevel.
  panel(m: Finish,w:number,h:number,d:number,r:number,x:number,y:number,z:number,flip=false) {
    const f=Math.min(.7,d*.27,r*.37), a=w/2-f,b=h/2-f,t=r-f;
    const p=new T.Shape();
    p.moveTo(a-t,b);p.lineTo(-a+t,b);p.absarc(-a+t,b-t,t,Math.PI/2,Math.PI,false);
    p.lineTo(-a,-b+t);p.absarc(-a+t,-b+t,t,Math.PI,Math.PI*1.5,false);
    p.lineTo(a-t,-b);p.absarc(a-t,-b+t,t,Math.PI*1.5,tau,false);
    p.lineTo(a,b-t);p.absarc(a-t,b-t,t,0,Math.PI/2,false);
    const geo=new T.ExtrudeGeometry(p,{depth:d-2*f,curveSegments:5,bevelSegments:3,
      bevelThickness:f,bevelSize:f,bevelEnabled:true});
    const {position,uv}=geo.attributes;
    if(m.map)for(let i=0;i<position.count;i++)uv.setXY(i,position.getX(i)/w+.5,position.getY(i)/h+.5);
    geo.translate(0,0,f-d/2);
    if(flip)geo.rotateY(Math.PI);
    this.add(m,geo,x,y,z);
  }

  mount(g: T.Group) {
    for(const [mat,parts] of this.batches){
      const indexed=parts.every(p=>p.index!==null);
      const inputs=parts.map(p=>indexed||!p.index ? p : p.toNonIndexed());
      const geo=inputs.length===1 ? inputs[0] : mergeBufferGeometries(inputs);
      if(!geo)throw Error('Incompatible accessory surfaces');
      geo.scale(.001,.001,.001);
      const m=new T.Mesh(geo,mat);
      m.castShadow=true;m.receiveShadow=true;
      g.add(m);
    }
  }
}

export function stool(g:T.Group) {
  const b=new Bench(), brass=polished(), lacquer=finish(0x172e50,.30,.16);
  const velvet=finish(0x416989,.82,0,printMap(1024,256,textile));
  const seat=finish(0x457893,.84,0,printMap(512,512,cushion)), welt=finish(0x9cd6d8,.58);
  // Retain the seat anchor and foot plane. Let the padded centre crown by 9 mm.
  b.turn(lacquer,[[0,-498],[193,-498],[206,-497],[212,-493],[214,-487],[211,-482],
    [196,-477],[174,-472],[146,-465],[115,-456],[92,-441],[78,-424],[72,-402],[61,-395],[0,-394]]);
  b.turn(brass,[[191,-482],[212,-482],[214,-479],[212,-476],[192,-474],[191,-482]]);
  b.bead(brass,143,2.4,-463);
  b.bead(brass,79,3,-423);
  b.turn(lacquer,[[0,-409],[58,-409],[67,-401],[66,-388],[52,-374],[47,-360],[41,-320],
    [37,-266],[38,-224],[42,-184],[51,-152],[59,-143],[67,-136],[0,-130]],112,14,4);
  b.turn(brass,[[44,-393],[66,-393],[69,-389],[68,-383],[58,-378],[54,-371],[51,-355],[47,-353],[44,-393]]);
  b.bead(brass,49,2.8,-351);
  b.bead(brass,52,3.5,-154);
  b.turn(brass,[[48,-148],[55,-148],[62,-141],[65,-132],[74,-127],[70,-120],[48,-148]]);
  b.turn(lacquer,[[0,-131],[64,-131],[91,-120],[138,-103],[182,-92],[219,-87],[232,-80],[233,-70],[0,-70]]);
  b.bead(brass,147,2.8,-101);
  b.turn(brass,[[211,-84],[233,-84],[238,-81],[241,-76],[239,-71],[234,-69],[218,-69],[211,-84]]);
  b.turn(velvet,[[220,-72],[232,-69],[238,-65],[240,-58],[241,-46],[240,-34],[238,-27],[231,-22]],128,16,2.7);
  b.bead(welt,236,3.3,-24); b.bead(brass,237,2,-68);
  const top=new T.LatheGeometry([[217,-30],[232,-27],[237,-21],[235,-14],[221,-5],
    [206,0],[179,5],[130,8],[70,9],[0,9]].map(([r,y])=>new T.Vector2(r,y)),96);
  const {position,uv}=top.attributes;
  for(let i=0;i<position.count;i++)uv.setXY(i,position.getX(i)/476+.5,position.getZ(i)/476+.5);
  b.add(seat,top);
  for(let i=0;i<16;i++){
    const a=tau*i/16;
    b.add(brass,new T.SphereGeometry(4.3,12,8),239*Math.sin(a),-46,239*Math.cos(a));
  }
  b.mount(g);
}

export function cup(g:T.Group) {
  const b=new Bench(), edge=polished(), china=finish(0xfff8e9,.24,.04);
  const glaze=finish(0x97cad6,.29,.04,printMap(1024,512,porcelain));
  b.turn(china,[[0,-64],[25,-64],[26,-67],[30,-67],[32,-65],[32,-60],[35,-57],[36,-52],[0,-52]]);
  b.turn(glaze,[[31,-60],[34,-58],[36,-54],[37,-48],[39,-29],[41,-4],[43,24],[45,51],[46,60],[46.5,63]]);
  b.turn(china,[[46.5,63],[46.5,64],[46,65],[45,65.5],[43.5,65],[42.5,63],[42,59],
    [40,39],[35,-21],[32,-46],[27,-53],[0,-53]]);
  b.bead(edge,45.45,1.24,65);b.bead(edge,36.9,1.1,-51.5);
  b.bead(edge,45,1.1,51);
  b.mount(g);
  const surface=new T.Mesh(new T.CircleGeometry(teaRadius,64).rotateX(-Math.PI/2),
    finish(0x944819,.18,.03,printMap(256,256,tea)));
  surface.name='Tea';
  surface.position.y=fillHeight;
  surface.receiveShadow=true;
  g.add(surface);
}

// Intersect a level plane with the tapered inner wall of the moving cup.
// Use an analytic ellipse. No per-frame vertex rebuild, and seeking is deterministic.
const fillHeight=.0514, teaRadius=.0418;
export function levelTea(g:T.Group, tilt:number, yaw=0) {
  const surface=g.getObjectByName('Tea');
  if(!surface)return;
  const t=Math.tan(tilt);
  const y=Math.min(fillHeight,.0625-.0428*Math.abs(t));
  const slope=.092, r=.03725+slope*y;
  const a=1-slope*slope*t*t, z=-r*slope*t/a;
  surface.position.set(-Math.sin(yaw)*z,y-t*z,Math.cos(yaw)*z);
  surface.rotation.set(tilt,-yaw,0,'YXZ');
  surface.scale.set(r/(teaRadius*Math.sqrt(a)),1,r/(teaRadius*a*Math.cos(tilt)));
}

export function phone(g:T.Group) {
  const b=new Bench(), brass=polished(), alloy=finish(0x82b5bf,.31,.44);
  const dark=finish(0x0d1c2d,.24,.23), lens=finish(0x183b65,.14,.34);
  const white=finish(pearl,.26), sky=finish(0x8fdbee,.18,.22);
  b.panel(alloy,83,162,10,12,0,0,0);
  b.panel(brass,81.6,160.8,1.35,11.6,0,0,4.72);
  b.panel(finish(0x63b9cb,.3,.08,printMap(512,1024,casePrint)),80,159.3,1.6,11,0,0,5.61);
  b.panel(dark,82,161,1.7,11.8,0,0,-4.92);
  b.panel(finish(0x366b9d,.29,0,printMap(512,1024,screen)),77.4,156.5,.72,9.9,0,0,-5.94,true);
  b.panel(dark,20.2,5,.8,2.5,0,71,-6.43);
  b.button(lens,1.35,.41,6.5,71,-6.9);
  b.panel(alloy,26,50,3,13,-23.5,49,7.42);
  for(const y of [60.5,37.5]){
    const x=-23.5;
    b.button(brass,10.65,3.4,x,y,9.33);
    b.button(dark,9.74,2.7,x,y,10.23);
    b.bezel(alloy,8.48,.34,x,y,11.65);
    b.button(lens,7.46,.81,x,y,11.59);
    b.button(dark,5.08,.38,x,y,12.01);
    b.bezel(lens,3.4,.44,x,y,12.2);
    b.button(sky,1.42,.24,x-3.65,y+3.9,12.22);
    b.button(white,.65,.22,x-1.72,y+5.41,12.28);
  }
  b.button(brass,4.4,1.8,-2.9,61.9,6.82);
  b.button(white,3.55,1,-2.9,61.9,7.65);
  b.button(dark,1.32,1,-2.9,51.3,6.66);
  for(const [side,y,h] of [[-1,32,18],[-1,9,18],[1,21,27]]){
    b.add(brass,new T.CapsuleGeometry(1.6,h,5,10),side*41.35,y,0);
  }
  b.add(dark,new T.CapsuleGeometry(1.55,10,5,12).rotateZ(Math.PI/2),0,-80.65,0);
  for(const side of [-1,1])for(let i=0;i<5;i++)
    b.add(dark,new T.SphereGeometry(.98,10,8),side*(13+3.4*i),-80.81,0);
  b.mount(g);
}

export function watch(g:T.Group) {
  const b=new Bench(), brass=polished(), leather=finish(0x1d4561,.64,.04);
  const lining=finish(0x805139,.68), edge=finish(0x62a2aa,.5);
  // The band is hollow and ends between the lugs. Local +Y goes up the arm.
  const start=.54, length=tau-2*start;
  const band=(r:number,w:number,m:Finish,inside=false)=>{
    const geo=new T.CylinderGeometry(r,r,w,72,1,true,start,length);
    if(inside){
      // Reverse both winding and normals for the inner lining, including GLB export.
      const index=geo.getIndex()!, normals=geo.attributes.normal;
      for(let i=0;i<index.count;i+=3){
        const v=index.getX(i);index.setX(i,index.getX(i+1));index.setX(i+1,v);
      }
      for(let i=0;i<normals.count;i++)normals.setXYZ(i,-normals.getX(i),-normals.getY(i),-normals.getZ(i));
    }
    b.add(m,geo);
  };
  band(35,20,leather);
  band(32,19,lining,true);
  for(const sign of [-1,1]){
    const lip=new T.RingGeometry(32,35,72,1,start,length).rotateX(Math.PI/2).rotateY(-Math.PI/2);
    if(sign>0)lip.rotateZ(Math.PI);
    b.add(leather,lip,0,10*sign);
    b.add(edge,new T.TorusGeometry(34.7,.64,6,64,length)
      .rotateZ(start).rotateX(Math.PI/2).rotateY(-Math.PI/2),0,9.6*sign);
    for(let i=0;i<30;i++){
      const a=.59+i*.171;
      b.add(edge,new T.BoxGeometry(3.45,.65,.53).rotateY(a),35*Math.sin(a),sign*7.5,35*Math.cos(a));
    }
    for(const top of [-1,1])
      b.add(brass,new T.BoxGeometry(9,3.4,5.25).rotateY(sign*.31),sign*18,top*10.65,32.4);
    b.add(brass,new T.CylinderGeometry(1.55,1.55,23,16),sign*20.5,0,29.7);
  }
  b.panel(brass,14,21,2.6,3,0,0,-35);
  b.panel(leather,10,17,1.2,2,0,0,-36.25);
  b.button(brass,21,7.4,0,0,36.2);
  b.button(finish(blue,.31),20.3,2,0,0,39.7);
  b.bezel(brass,19.55,1.76,0,0,40.25);
  // Twelve o'clock follows the strap, perpendicular to the forearm.
  b.add(finish(blue,.47,.045,printMap(512,512,dial)),new T.CircleGeometry(18.55,64)
    .rotateZ(Math.PI/2),0,0,40.92);
  b.bezel(brass,17.96,.38,0,0,41.18);
  const hand=(m:Finish, len:number, width:number, angle:number, z:number) => {
    const geo=new T.BoxGeometry(width,len,.29).translate(0,len/2-1.7,0).rotateZ(Math.PI/2-angle);
    b.add(m,geo,0,0,z);
  };
  hand(brass,12.1,1.6,-.986,41.22);
  hand(finish(pearl,.33),16.3,1.05,.838,41.62);
  hand(finish(0xf08c64,.38),17.2,.45,2.84,42.02);
  b.button(brass,1.37,1.15,0,0,41.88);
  b.add(brass,new T.CylinderGeometry(2.15,2.15,3.35,18).rotateX(Math.PI/2),0,21.5,37.6);
  b.add(edge,new T.SphereGeometry(1.68,12,8),0,23.1,37.6);
  b.mount(g);
}
