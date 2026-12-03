import { stage } from '../../../frontend/src/engine/stage';
import type { CamShotId } from '../../../frontend/src/engine/types';
import { ShadowMaterial, Vector3 } from 'three';
import type { SkinnedMesh } from '../../../frontend/node_modules/three';
import browFront from '../v11/设定眉眼正面.jpg?url';
import browSide from '../v11/设定眉眼侧面.jpg?url';
import cheekFront from '../v15/脸侧设定正面.png?url';
import cheekSide from '../v15/脸侧设定侧面.png?url';

import skirtFront from '../v27/面料设定.png?url';
import skirtSide from '../v26/裙褶设定侧面.jpg?url';
import tailSide from '../v28/鱼尾侧面.png?url';
import tailFront from '../v28/鱼尾正面.png?url';
import shoeFront from '../v31/鞋履设定正面.jpg?url';
import shoeSide from '../v31/鞋履设定侧面.jpg?url';

const el = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const shot = el<HTMLSelectElement>('shot');
const status = el('status');
const angles = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-angle]'));
const controls = Array.from(document.querySelectorAll<HTMLButtonElement | HTMLSelectElement>('button,select'));
let angle = 0;
let breeze = false;
let originalFov: number | undefined;

function showReference() {
  const side = angle >= 55 && angle < 145;
  const eyes = ['eyes','hairline','expressions','fringe'].includes(shot.value);
  const ref = el<HTMLImageElement>('reference');
  const cheeks = shot.value === 'cheeks';
  if (shot.value === 'shoes') {
    ref.src = side ? shoeSide : shoeFront;
    ref.alt = '舞鞋设定 · ' + (side ? '侧面' : '正面');
    el('caption').textContent = ref.alt;
    return;
  }
  ref.src = shot.value === 'tail' ? (side ? tailSide : tailFront) : shot.value === 'skirt' ? (side ? skirtSide : skirtFront) : cheeks ? (side ? cheekSide : cheekFront) : eyes ? (side ? browSide : browFront) : '/reference/' + (side ? 'side' : 'front') + '.jpg';
  ref.alt = shot.value === 'tail' ? (side ? '鱼尾设定 · 侧面扬尾' : '鱼尾设定 · 正面垂尾') : (shot.value === 'skirt' ? '裙褶设定' : cheeks ? '脸侧发型设定' : eyes ? '眉眼设定' : '上衣设定') + (side ? ' · 侧面' : ' · 正面');
  el('caption').textContent = ref.alt;
}
function frame() {
  const crest = shot.value === 'cowlick';
  const hairDetail = shot.value === 'hair' || crest;
  const fromBelow = shot.value === 'hairline';
  const eyeDetail = shot.value === 'eyes' || fromBelow || shot.value === 'expressions' || shot.value === 'fringe';
  const cheekDetail = shot.value === 'cheeks';
  const curls = shot.value === 'curls';
  const skirt = shot.value === 'skirt';
  const tail = shot.value === 'tail';
  const shoes = shot.value === 'shoes';
  const outfit = shot.value === 'outfit' || curls || skirt || tail;
  const liner = shot.value === 'liner';
  const apron = shot.value === 'apron';
  const camera = stage.threeCamera;
  if ((cheekDetail || tail || shoes) && originalFov === undefined) originalFov = camera.fov;
  if (originalFov !== undefined) {
    camera.fov = cheekDetail ? 13 : tail ? 10 : shoes ? 18 : originalFov;
    camera.updateProjectionMatrix();
    if (!cheekDetail && !tail && !shoes) originalFov = undefined;
  }
  stage.playReviewShot(hairDetail || eyeDetail || cheekDetail || outfit || liner || apron || shoes ? 'close' : shot.value as CamShotId, undefined, true);
  const p = stage.threeCamera.position;
  const r = Math.hypot(p.x, p.z);
  const a = angle * Math.PI / 180;
  p.x = r * Math.sin(a);
  p.z = r * Math.cos(a);
  if (shoes) {
    const height = Math.max(.38, .46 / camera.aspect);
    stage.setReviewOrbit(.087, height / (2 * Math.tan(camera.fov * Math.PI / 360)), a, .105, -.015);
  } else if (shot.value === 'bust' || outfit || liner || apron || hairDetail || eyeDetail || cheekDetail) {
    const [vertical,horizontal,center] = skirt ? [.64,.76,1.065] : curls ? [.89,.87,1.43] : apron ? [.79,.75,1.16] : liner ? [1.05,.80,.99] : outfit ? [.86,.73,1.255] : cheekDetail ? [.405,.40,1.654] : fromBelow ? [.245,.30,1.705] : eyeDetail ? [.32,.30,1.658] : hairDetail ? [.62,.65,1.59] : [.50,.63,1.413];
    const low = el('tailPose')?.getAttribute('aria-pressed') === 'true';
    const height = crest ? Math.max(.36,.38/camera.aspect) : tail ? Math.max(low ? .91 : .76,1.18/camera.aspect) : Math.max(vertical,horizontal/camera.aspect);
    const distance = height / (2*Math.tan(camera.fov*Math.PI/360));
    stage.setReviewOrbit(crest ? 1.708 : tail ? (low ? .72 : .89) : center, distance, a, (fromBelow ? -55 : liner ? -9 : 0)*Math.PI/180,tail ? -.35 : 0);
  }
  if (!document.querySelector('aside')!.hidden) showReference();
  for (const b of angles) b.setAttribute('aria-pressed', String(Number(b.dataset.angle) === angle));
}
async function open() {
  controls.forEach(c => c.disabled = true);
  stage.init(el('viewport'));
  stage.setQuality({pbr:true, physics:false});
  stage.setStagePlatform({show:false});
  stage.setBackground('#626781');
  const ground = stage.threeScene.children.find(o => o.type === 'Mesh' && o.receiveShadow);
  if (ground && 'material' in ground) ground.material = new ShadowMaterial({opacity:.22});
  function setTextileLight(side: boolean) {
    stage.setCharacterLighting({enabled:true,preset:'default',profile:{direction:side ? 58 : -26,contrast:25,color:'#fff5f3',toon:false,outline:false}});
    el('rimLight').setAttribute('aria-pressed',String(side));
  }
  setTextileLight(false);
  el('rimLight').onclick=()=>setTextileLight(el('rimLight').getAttribute('aria-pressed')!=='true');
  stage.setReviewCameraActive(true);
  const [info, pose] = await Promise.all([
    stage.loadModel('/model/深蓝鲸女仆.pmx'),
    fetch('/model/preview-pose.json').then(r => { if (!r.ok) throw Error('展示姿势加载失败'); return r.json(); })
  ]);
  if (!info.supportsPbr) throw Error('角色材质清单未加载');
  stage.setReviewPosePaused(true);
  const mesh = stage.avatarRoot as SkinnedMesh;
  const groom = mesh.getObjectByName('单根发丝');
  if (!groom?.userData.strands) throw Error('V10 单根发丝未加载');
  const query = new URLSearchParams(location.search);
  const initialView = query.get('view');
  shot.add(new Option('低头看刘海','fringe'));
  if (mesh.skeleton.getBoneByName('WH_daimao_0')) shot.add(new Option('呆毛近景','cowlick'));
  const expression = document.createElement('select');
  expression.setAttribute('aria-label','官方表情');
  expression.add(new Option('自然表情',''));
  const symbols = [['FaceRed','脸红'],['涙','眼泪'],['星目','星眼'],['星目2','星眼二'],
    ['はぁと','爱心眼'],['はぁと2','爱心眼二'],['照れ','害羞'],['照れ2','害羞二'],
    ['汗','汗滴'],['？','疑问'],['！','感叹'],['#','生气'],['#2','生气二'],
    ['ZZZ','困倦'],['はちゅ','亲吻'],['惊','惊讶'],['……','无语']];
  for (const [key,label] of symbols) {
    if (mesh.morphTargetDictionary?.[key] !== undefined) expression.add(new Option(label,key));
  }
  if (expression.options.length > 1) {
    shot.add(new Option('表情近景','expressions'));
    shot.after(expression);
    expression.onchange = () => {
      for (const option of Array.from(expression.options)) {
        if (option.value) mesh.morphTargetInfluences![mesh.morphTargetDictionary![option.value]] = Number(option.selected);
      }
    };
  }
  if (Array.isArray(mesh.material) && mesh.material.some(m => m.name === '舞鞋 · 漆皮踝带')) {
    shot.add(new Option('舞鞋与踝扣', 'shoes'));
    if (initialView === 'shoes') angle = 35;
  }
  const tailId = mesh.morphTargetDictionary?.['鲸尾垂落'];
  if (tailId !== undefined) {
    shot.add(new Option('鱼尾与裙下衔接','tail'));
    const button=document.createElement('button');
    const dropped=initialView==='tail' && query.get('pose')==='low';
    button.id='tailPose';button.textContent='垂尾';button.setAttribute('aria-pressed',String(dropped));
    mesh.morphTargetInfluences![tailId]=dropped?1:0;
    el('rimLight').before(button);
    button.onclick=()=>{
      const low=button.getAttribute('aria-pressed')!=='true';
      mesh.morphTargetInfluences![tailId]=low?1:0;
      button.setAttribute('aria-pressed',String(low));frame();
    };
    if (initialView==='tail') angle=dropped?0:90;
  }
  if (Array.isArray(mesh.material) && mesh.material.some(m=>m.name==='靛蓝 · 裙内哑光针织'))
    shot.add(new Option('抬膝看内胆','liner'));
  if (Array.isArray(mesh.material) && mesh.material.some(m=>m.name.startsWith('04_绣鲸围裙') && m.name.endsWith('固定裙头')))
    shot.add(new Option('左右跨步看围裙','apron'));
  if (mesh.skeleton.getBoneByName('WH_rear_00_0')) shot.add(new Option('转头抬臂看卷发','curls'));
  if (Array.isArray(mesh.material) && mesh.material.some(m=>m.name==='潮纹织锦 · 外裙')) shot.add(new Option('裙面与裙边','skirt'));
  if (initialView==='curls') angle=35;
  if (initialView && Array.from(shot.options).some(option => option.value === initialView)) shot.value=initialView;
  if (initialView === 'hairline') { shot.value=initialView; angle=35; }
  const requestedAngle = angles.find(button => button.dataset.angle === query.get('angle'));
  if (requestedAngle) angle = Number(requestedAngle.dataset.angle);
  const rest = (mesh.geometry as unknown as {bones:{pos:number[]}[]}).bones;
  mesh.skeleton.bones.forEach((b,i) => {
    b.position.fromArray(rest[i].pos);
    b.quaternion.identity();
    b.scale.setScalar(1);
    const transform = pose[b.name];
    if (transform) {
      const [d,q,s] = transform;
      b.position.x += d[0]; b.position.y += d[1]; b.position.z += d[2];
      b.quaternion.fromArray(q); b.scale.fromArray(s);
    }
  });
  const legChecks = mesh.skeleton.bones.filter(b=>/^[左右](?:足|ひざ)D?$/.test(b.name))
    .map(bone=>({bone, rest:bone.quaternion.clone()}));
  const bendAxis = new Vector3(1,0,0);
  const tiltAxis = new Vector3(0,0,1);
  const torso = mesh.skeleton.bones.filter(b=>b.name==='下半身' || b.name==='上半身')
    .map(bone=>({bone, rest:bone.quaternion.clone()}));
  const head = mesh.skeleton.getBoneByName('頭')!;
  const arm = mesh.skeleton.getBoneByName('左腕')!;
  const headRest=head.quaternion.clone(), armRest=arm.quaternion.clone();
  const upAxis = new Vector3(0,1,0);
  const hairContacts = mesh.geometry.userData.MMD?.rigidBodies?.some(
    (body: {name: string}) => body.name === 'WH_contact_upperBack');
  let apronFrame = 0;
  function poseForView() {
    expression.hidden = shot.value !== 'expressions';
    if (expression.hidden && expression.value) {
      expression.value = '';
      expression.dispatchEvent(new Event('change'));
    }
    cancelAnimationFrame(apronFrame);
    head.quaternion.copy(headRest); arm.quaternion.copy(armRest);
    if (shot.value==='fringe') head.rotateX(32*Math.PI/180);
    const simulate = shot.value==='curls';
    stage.setReviewPosePaused(true,simulate || hairContacts);
    stage.setQuality({physics:simulate || hairContacts});
    if (simulate) {
      const start=performance.now();
      function turn(now: number) {
        // One turn and return, followed by a quiet interval for the long curls to settle.
        const phase=hairContacts ? Math.min(1,((now-start)%6400)/4200)*2*Math.PI : (now-start)*Math.PI/2150;
        head.quaternion.copy(headRest);
        head.rotateOnAxis(upAxis,.58*Math.sin(phase));
        arm.quaternion.copy(armRest);
        arm.rotateOnAxis(tiltAxis,.70*(.5-.5*Math.cos(phase)));
        mesh.updateMatrixWorld(true);
        apronFrame=requestAnimationFrame(turn);
      }
      turn(start);
    }
    for (const {bone,rest} of torso) bone.quaternion.copy(rest);
    for (const {bone,rest} of legChecks) {
      const raised=bone.name.startsWith('右'), knee=bone.name.includes('ひざ');
      if (shot.value==='liner') bone.quaternion.setFromAxisAngle(bendAxis,(knee ? (raised ? 65 : 0) : (raised ? -80 : 8))*Math.PI/180);
      else bone.quaternion.copy(rest);
    }
    if (shot.value==='apron') {
      const start=performance.now();
      function step(now: number) {
        const lean=Math.cos((now-start)*Math.PI/1900);
        for (const {bone} of torso)
          bone.quaternion.setFromAxisAngle(tiltAxis,(bone.name==='下半身'?12:-10)*lean*Math.PI/180);
        for (const {bone} of legChecks) {
          if (bone.name.includes('ひざ')) continue;
          bone.quaternion.setFromAxisAngle(tiltAxis,((bone.name.startsWith('左')?27:-27)-10*lean)*Math.PI/180);
        }
        mesh.updateMatrixWorld(true);
        apronFrame=requestAnimationFrame(step);
      }
      step(start);
    }
    mesh.updateMatrixWorld(true);
    frame();
  }
  angles.forEach(b => b.onclick = () => {angle = Number(b.dataset.angle); frame();});
  shot.onchange = poseForView;
  el('compare').onclick = () => {
    const aside = document.querySelector('aside')!;
    aside.hidden = !aside.hidden;
    el('compare').setAttribute('aria-pressed', String(!aside.hidden));
    if (!aside.hidden) showReference();
  };
  const influences = mesh.morphTargetInfluences!, dict = mesh.morphTargetDictionary!;
  let epoch = 0;
  function wind(now: number) {
    if (!breeze) return;
    const phase = (now-epoch)/1200 % 3;
    const i = Math.floor(phase), u = phase - i, w = u*u*(3-2*u);
    influences[dict['微风A']] = i===0 ? w : i===1 ? 1-w : 0;
    influences[dict['微风B']] = i===1 ? w : i===2 ? 1-w : 0;
    requestAnimationFrame(wind);
  }
  el('wind').onclick = () => {
    breeze = !breeze;
    el('wind').setAttribute('aria-pressed', String(breeze));
    if (breeze) {epoch = performance.now(); requestAnimationFrame(wind);}
    else {influences[dict['微风A']] = influences[dict['微风B']] = 0;}
  };
  poseForView();
  controls.forEach(c => c.disabled = false);
  status.hidden = true;
  stage.canvas!.dataset.format = info.format;
  stage.canvas!.dataset.strands = String(groom.userData.strands);
}
open().catch(error => {status.hidden=false; status.textContent='模型加载失败 · '+error.message; console.error(error);});
