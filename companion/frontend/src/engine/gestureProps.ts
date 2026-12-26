import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three-stdlib';
import { CupGrip } from './cupGrip';
import { cup, levelTea, phone, stool, watch } from './gestureModels';
import pack from '../../../assets/motions/xiaokeai-original/manifest.json';

const rows = new Map(pack.motions.map(row => [row.file, row]));

export function stageMotion(url: string) {
  try {
    const path = decodeURIComponent(url.split(/[?#]/)[0]);
    const file = path.slice(path.lastIndexOf('/') + 1);
    if (path.endsWith('/motions/' + pack.pack + '/' + file)) return rows.get(file);
  } catch { /* A malformed external path has no stage accessories. */ }
}

type Model = THREE.SkinnedMesh;
type Part = THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
const up = new THREE.Vector3(0, 1, 0);
const gold = 0xe3ba79, ink = 0x20385b, mist = 0xa5d9d9, porcelain = 0xf7efe0;

function part(group: THREE.Group, geometry: THREE.BufferGeometry, color: number, x=0, y=0, z=0): Part {
  const metal = color === gold;
  const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
    color, roughness: metal ? .29 : .54, metalness: metal ? .7 : .07,
  }));
  mesh.position.set(x,y,z);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  group.add(mesh);
  return mesh;
}

function headphones(g: THREE.Group) {
  part(g, new THREE.TorusGeometry(.158, .012, 10, 52, Math.PI), ink, 0, .027, -.029);
  for (const sign of [-1,1]) {
    const x = sign * .16;
    part(g, new THREE.SphereGeometry(.068, 24, 16), ink, x, .01, -.009).scale.set(.55, 1.08, 1);
    part(g, new THREE.CylinderGeometry(.054, .06, .019, 40), mist, x*1.15,.01,-.009).rotation.z = -sign*Math.PI/2;
    part(g, new THREE.TorusGeometry(.041, .003, 8, 36), gold, x*1.22,.01,-.009).rotation.y = Math.PI/2;
  }
}

function gift(g: THREE.Group) {
  const ribbon = 0xbf4960;
  part(g, new RoundedBoxGeometry(.178,.118,.134,3,.005), 0x78c8b9);
  part(g, new RoundedBoxGeometry(.184,.027,.14,3,.004), porcelain, 0,.049);
  part(g, new THREE.BoxGeometry(.024,.124,.142), ribbon, 0,.002);
  part(g, new THREE.BoxGeometry(.186,.124,.024), ribbon, 0,.002);
  for (const sign of [-1,1]) {
    const loop = part(g, new THREE.TorusGeometry(.023,.005,8,30), ribbon, .021*sign,.08);
    loop.scale.set(1.12,.53,1);
    loop.rotation.z = sign*.41;
  }
  part(g, new THREE.SphereGeometry(.012,16,10), gold, 0,.072);
}

function paperStar(g: THREE.Group) {
  const positions: number[] = [];
  const point = (k: number) => {
    const a = k*Math.PI/5, r = k%2 ? .024 : .043;
    return [r*Math.sin(a), r*Math.cos(a), 0];
  };
  for (let i=0; i<10; ++i) {
    positions.push(0,0,.017, ...point(i+1), ...point(i), 0,0,-.017, ...point(i), ...point(i+1));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions,3));
  geo.computeVertexNormals();
  part(g, geo, 0xffb13f);
}

function paperPlane(g: THREE.Group) {
  // Creased keel, contrasting lining and a folded tip. The nose points along +X.
  function fold(color: number, coords: number[]) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(coords,3));
    geo.computeVertexNormals();
    const sheet = part(g, geo, color);
    sheet.material.side = THREE.DoubleSide;
    sheet.material.flatShading = true;
  }
  for (const side of [-1,1]) {
    const nose = [.156,.028,0], spine = [-.083,.026,.014*side];
    const tip = [-.119,.061,.105*side];
    fold(0x2497a2, [...nose,-.072,-.015,0,...spine]);
    fold(0xfff3d5, [...nose,...spine,...tip]);
    fold(0x4db5b8, [...nose,...tip,-.119,.049,.125*side]);
    fold(0x176775, [...nose,-.119,.049,.125*side,-.104,.036,.115*side]);
  }
}

function butterfly(g: THREE.Group) {
  const oval = (parent: THREE.Group, color: number, x: number, y: number, z: number,
    w: number, h: number, angle: number) => {
    const m = part(parent,new THREE.SphereGeometry(1,18,12),color,x,y,z);
    m.scale.set(w,h,.0016);
    m.rotation.z = angle;
  };
  for (const sign of [-1,1]) {
    const wing = new THREE.Group();
    wing.name = sign === 1 ? 'leftWing' : 'rightWing';
    g.add(wing);
    const spot = (color: number,x: number,y: number,z: number,w: number,h: number,angle=0) =>
      oval(wing,color,x*sign,y,z,w,h,angle*sign);
    spot(ink,.026,.026,0,.021,.04,-.77);
    spot(0xf58349,.024,.025,.0016,.016,.032,-.77);
    spot(0xffce66,.015,.019,.003,.009,.019,-.77);
    spot(ink,.023,-.015,0,.020,.024,.68);
    spot(0xffaa56,.022,-.014,.002,.016,.019,.68);
    spot(porcelain,.040,.049,.002,.0028,.0032);
    spot(porcelain,.049,.041,.002,.0023,.0025);
    spot(ink,.028,-.02,.004,.005,.006);
    spot(0x88ded3,.028,-.02,.005,.003,.004);
    oval(g,ink,.006*sign,.027,0,.0009,.013,-sign*.42);
  }
  oval(g,ink,0,0,.003,.0043,.022,0);
}

const makers = { 座椅: stool, 水杯: cup, 手机: phone, 腕表: watch, 耳机: headphones,
  礼盒: gift, 纸星星: paperStar, 蝴蝶: butterfly, 纸飞机: paperPlane };
type Prop = keyof typeof makers;
const ease = THREE.MathUtils.smoothstep;

/** Visual-only props, detached from PMX so physics, picking and motion exports stay untouched. */
export class GestureProps {
  readonly root = new THREE.Group();
  private pieces = new Map<Prop, THREE.Group>();
  private current = '';
  private grips = new Map<string, CupGrip | undefined>();
  private held?: CupGrip;
  private row?: typeof pack.motions[number];
  get motion() { return this.row; }
  private scale: number;
  private seatHeight: number;
  private hipZ: number;
  private readonly a = new THREE.Vector3();
  private readonly b = new THREE.Vector3();
  private readonly c = new THREE.Vector3();
  private readonly rotation = new THREE.Quaternion();

  constructor(private readonly rig: Model) {
    this.root.name = 'Original gesture props';
    const hip = this.bone('右足'), ankle = this.bone('右足首');
    const hipY = hip?.getWorldPosition(this.a).y ?? 1.064;
    this.hipZ = this.a.z - rig.position.z;
    this.scale = THREE.MathUtils.clamp((hipY - (ankle?.getWorldPosition(this.b).y ?? .116)) / .948, .7, 1.3);
    this.seatHeight = hipY - .562 * this.scale;
  }

  private bone(name: string) { return this.rig.skeleton.getBoneByName(name); }

  private piece(name: Prop) {
    let g = this.pieces.get(name);
    if (!g) {
      g = new THREE.Group();
      g.name = name;
      makers[name](g);
      this.pieces.set(name, g);
      this.root.add(g);
    }
    g.visible = true;
    return g;
  }

  restore() {
    this.held?.restore();
    this.held = undefined;
  }

  update(url: string, seconds: number) {
    this.restore();
    if (url !== this.current) {
      this.current = url;
      this.row = stageMotion(url);
      for (const g of this.pieces.values()) g.visible = false;
    }
    const row = this.row;
    if (!row?.props.length) return;
    const f = seconds * pack.fps;
    const s = this.scale, id = row.id;
    const { a,b,c,rotation } = this;
    this.rig.getWorldQuaternion(rotation);
    for (const raw of row.props) {
      if (!Object.hasOwnProperty.call(makers, raw)) continue;
      const name = raw as Prop;
      const prop = this.piece(name);
      prop.scale.setScalar(s);
      prop.quaternion.copy(rotation);
      if (name === '座椅') {
        prop.position.set(0, 0, this.hipZ - .445*s).applyQuaternion(rotation).add(this.rig.position);
        prop.position.y = this.seatHeight;
        prop.scale.y = this.seatHeight / .498;
        continue;
      }
      if (name === '耳机') {
        const head = this.bone('頭');
        if (head) {
          head.getWorldPosition(prop.position);
          head.getWorldQuaternion(prop.quaternion);
          prop.position.add(c.set(0, .001, .018).multiplyScalar(s).applyQuaternion(prop.quaternion));
          prop.scale.set(.78*s, .93*s, .90*s);
        } else prop.visible = false;
        continue;
      }
      const side = id === 123 || name === '腕表' ? '左' : '右';
      const wrist = this.bone(side + '手首'), knuckle = this.bone(side + '中指１');
      if (!wrist || !knuckle) { prop.visible = false; continue; }
      wrist.getWorldPosition(a);
      knuckle.getWorldPosition(b);
      if (name === '纸星星') {
        const open = ease(f,104,117)*(1-ease(f,138,153));
        prop.visible = open > .001;
        prop.scale.multiplyScalar(open);
        prop.position.copy(b).add(c.set(0,.042*open,.012).multiplyScalar(s).applyQuaternion(rotation));
        prop.rotateZ(.16);
        prop.rotateY(-.24 + .45*ease(f,114,136));
        continue;
      }
      if (name === '蝴蝶') {
        const tip = this.bone('右人指３');
        const hip = this.bone('右足');
        if (!tip || !hip) { prop.visible = false; continue; }
        tip.getWorldPosition(a);
        hip.getWorldPosition(b);
        const enter = ease(f,45,76), leave = ease(f,123,159);
        const amount = ease(f,6,22)*(1-ease(f,155,168));
        prop.visible = amount > .001;
        if (!prop.visible) continue;
        prop.scale.multiplyScalar(amount);
        // Evaluate the flight independently of the previous frame, including after seeking.
        const air = 1-enter+leave;
        const across = ease(f,8,60);
        const x = f<100 ? .58-.91*across : -.29+1.05*ease(f,122,168);
        const y = f<100 ? .68+.121*Math.sin(Math.PI*across)+.04*Math.cos(f*.24)
          : .67+.18*Math.sin(Math.PI*leave)+.15*leave;
        b.add(c.set(x,y,.27).multiplyScalar(s).applyQuaternion(rotation));
        prop.position.copy(a).add(c.set(-.012,.038,.024).multiplyScalar(s).applyQuaternion(rotation)).lerp(b,air);
        prop.rotateZ(.18+.38*Math.sin(.135*f)*air);
        prop.rotateY(-.29+.44*air);
        const flutter = .42 + .24*Math.sin(.19*f) + air*(.34+.47*Math.sin(1.04*f));
        prop.children[0].rotation.y = flutter;
        prop.children[1].rotation.y = -flutter;
        continue;
      }
      if (name === '纸飞机') {
        const amount = ease(f,13,29)*(1-ease(f,116,127));
        prop.visible = amount > .001;
        if (!prop.visible) continue;
        prop.scale.multiplyScalar(amount);
        const flight = (f-81)/30;
        const release = ease(f,77,85);
        prop.position.copy(b).add(c.set(.029,.035,.032).multiplyScalar(s).applyQuaternion(rotation));
        // Reconstruct the launch point in character space so a scrub into
        // mid-flight produces exactly the same trajectory as normal playback.
        const hip = this.bone('右足');
        if (!hip) { prop.visible = false; continue; }
        hip.getWorldPosition(a);
        c.set(-.045+1.05*flight, .515+.58*flight-.52*flight*flight,
          .51+.82*flight).multiplyScalar(s).applyQuaternion(rotation);
        prop.position.lerp(a.add(c),release);
        prop.rotateY(-.97+.31*release);
        prop.rotateZ(.12+.25*release-.39*Math.max(0,flight));
        prop.rotateX(-.33+.18*release+.26*Math.sin(4*flight)*release);
        continue;
      }
      if (name === '腕表') {
        const elbow = this.bone('左ひじ');
        if (!elbow) { prop.visible = false; continue; }
        elbow.getWorldPosition(c);
        prop.position.lerpVectors(a,c,.12);
        prop.quaternion.setFromUnitVectors(up, c.sub(a).normalize());
        continue;
      }
      if (name === '水杯') {
        if (!this.grips.has(side)) this.grips.set(side, CupGrip.bind(this.rig, side));
        this.held = this.grips.get(side);
        if (this.held) {
          this.held.apply(prop, f, s, rotation);
          continue;
        }
      }
      const start = id === 123 ? 49 : id === 176 ? 35 : 11;
      const end = ({91:125,92:148,93:126,123:150,176:96} as Record<number,number>)[id];
      const amount = ease(f, start, start+13) * (1 - ease(f, end-13, end));
      prop.visible = amount > .001;
      if (!prop.visible) continue;
      prop.scale.multiplyScalar(amount);
      if (name === '礼盒') {
        const other = this.bone('左中指１');
        if (!other) { prop.visible = false; continue; }
        other.getWorldPosition(a);
        prop.position.lerpVectors(b,a,.5);
        c.set(0,.068*amount,.012);
      } else if (name === '手机') {
        const other = this.bone('左中指１');
        if (id === 92 && other) {
          other.getWorldPosition(a);
          prop.position.lerpVectors(b,a,.5);
          c.set(0,.023,-.014);
        } else {
          prop.position.copy(b);
          c.set(.035,.015,-.007);
          prop.rotateZ(-.14);
        }
        prop.rotateX(.27);
      } else {
        const tilt = id === 91 ? ease(f,30,64)*(1-ease(f,91,108)) : ease(f,67,98)*(1-ease(f,111,131));
        const sip = id === 91 ? 1 - .26*ease(f,73,82)*(1-ease(f,82,91)) : 1;
        prop.position.copy(b);
        c.set((side === '右' ? 1 : -1)*.02,-.023,-.015);
        const angle = .86*tilt*sip;
        prop.rotateX(-angle);
        levelTea(prop, angle);
      }
      prop.position.add(c.multiplyScalar(s).applyQuaternion(rotation));
    }
  }

  dispose() {
    this.restore();
    this.grips.clear();
    this.root.removeFromParent();
    this.root.traverse(obj => {
      if (obj instanceof THREE.Mesh) {
        obj.geometry.dispose();
        obj.material.map?.dispose();
        obj.material.dispose();
      }
    });
    this.pieces.clear();
  }
}
