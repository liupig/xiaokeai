import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { FXAAShader } from 'three/examples/jsm/shaders/FXAAShader.js';
import { MMDLoader, MMDPhysics } from 'three-stdlib';
import type { VRM } from '@pixiv/three-vrm';

import { makeMeshAvatar } from './avatar/mesh';
import { configureXiaokeaiFaceOverlays, loadMagnoliaMaterials, type MagnoliaMaterials } from './magnoliaMaterials';
import { BgmPlayer } from './bgm';
import { CameraRig, type IdleMoveKind } from './camera';
import { createDanceCamera } from './danceCamera';
import { PerformanceDirector } from './director';
import { ExpressionController } from './expression';
import { IdleAnimator } from './idle';
import { Lipsync } from './lipsync';
import { GLB_BONES, GLB_MORPHS, MMD_BONES, MMD_MORPHS } from './mappings';
import { StageContact } from './stageContact';
import { GestureProps } from './gestureProps';
import { GestureFace } from './gestureFace';
import { MotionPlayer, type MotionOutcome } from './motion';
import { isSmallPhysicsPart, PhysicsMotion } from './physicsMotion';
import { isMotionRejected } from '../features/assets/motionMeta';
import { readLighting, type LightingSettings } from '../features/lighting/preferences';
import { applyCharacterLights, CharacterLighting, CharacterLightingPass } from '../features/lighting/rendering';
import { StandController, type StandSlot } from './stand';
import type { ActionKey, Avatar, BoneKey, CamPreset, CamShotId, EmotionKey, QualityOptions, TouchZone } from './types';

import { outsideSafeFrame, predictFraming } from './framing';
import { acceptsShot, safeAutomaticShot } from './shotRules';

export type { StandSlot };

const PHY_STEP = 1 / 65; // MMDPhysics 内部最小步长
const MAX_PHY_STEPS = 4;
// Bullet 的阻尼按时间衰减。保留模型中比下限更强的阻尼。
const MIN_LINEAR_DAMPING = 0.45;
const MIN_ANGULAR_DAMPING = 0.82;
const PHY_SOLVER_ITERATIONS = 16;
/** PMX 从 MMD 单位（约 8cm）换成米。物理库假定缩放是 1，会临时改掉它。 */
const MMD_MODEL_SCALE = 0.08;

type AmmoWorldParts = {
  config: object;
  dispatcher: object;
  broadphase: object;
  solver: object;
};

type PhysicsHandle = MMDPhysics & { _ammoParts?: AmmoWorldParts | null };

type BoneTransform = { pos: THREE.Vector3; quat: THREE.Quaternion };
type PhysicsBodyParams = { type: number; boneIndex: number };
type MmdRigidBodyParams = PhysicsBodyParams & {
  positionDamping: number;
  rotationDamping: number;
};
type PhysicsBone = {
  bone: THREE.Bone;
  drivesPosition: boolean;
  animated: BoneTransform;
  motion: PhysicsMotion;
};

function captureBone(bone: THREE.Bone, target: BoneTransform) {
  target.pos.copy(bone.position);
  target.quat.copy(bone.quaternion);
}

function restorePhysicsPose(bones: PhysicsBone[]) {
  for (const { bone, animated } of bones) {
    bone.position.copy(animated.pos);
    bone.quaternion.copy(animated.quat);
  }
}

/** 舞台的摆位、朝向和米制缩放只用于显示。Ammo 始终使用 PMX 模型本地坐标。 */
function inMmdModelSpace<T>(mesh: THREE.Object3D, run: () => T): T {
  const parent = mesh.parent;
  const position = mesh.position.clone();
  const quaternion = mesh.quaternion.clone();
  const scale = mesh.scale.clone();
  try {
    mesh.parent = null;
    mesh.position.set(0, 0, 0);
    mesh.quaternion.identity();
    mesh.scale.setScalar(1);
    mesh.updateMatrixWorld(true);
    return run();
  } finally {
    mesh.parent = parent;
    mesh.position.copy(position);
    mesh.quaternion.copy(quaternion);
    mesh.scale.copy(scale);
    mesh.updateMatrixWorld(true);
  }
}

/** 刚体构造信息只在 new 的时候用，库本身不留引用，不销毁会跟着模型一起堆积。 */
const trackedBodyInfos = new Set<object>();
let mmdPhysicsPatched = false;

function ammoDestroy(obj: object | null | undefined) {
  if (!obj) return;
  const ammo = (globalThis as { Ammo?: { destroy?: (obj: object) => void } }).Ammo;
  if (typeof ammo?.destroy !== 'function') return;
  try { ammo.destroy(obj); } catch { /* 已经释放过 */ }
}

/**
 * 统一 update/warmup 使用的坐标，并跟踪库未释放的 Ammo 对象。
 */
function installMmdPhysicsFix() {
  const ammo = (globalThis as { Ammo?: Record<string, unknown> }).Ammo;
  if (!ammo || mmdPhysicsPatched) return;
  mmdPhysicsPatched = true;
  const proto = MMDPhysics.prototype as unknown as {
    update: (this: MMDPhysics, delta: number) => MMDPhysics;
    _init: (
      this: PhysicsHandle,
      mesh: THREE.SkinnedMesh,
      rigidBodyParams: object[],
      constraintParams: object[],
    ) => void;
    _createWorld: (this: PhysicsHandle) => object;
  };
  const origUpdate = proto.update;
  proto.update = function (delta: number) {
    return inMmdModelSpace(this.mesh, () => origUpdate.call(this, delta));
  };
  const origInit = proto._init;
  proto._init = function (mesh, rigidBodyParams, constraintParams) {
    const parent = mesh.parent;
    const pos = mesh.position.clone();
    const quat = mesh.quaternion.clone();
    const scale = mesh.scale.clone();
    try {
      origInit.call(this, mesh, rigidBodyParams, constraintParams);
    } catch (e) {
      mesh.parent = parent;
      mesh.position.copy(pos);
      mesh.quaternion.copy(quat);
      mesh.scale.copy(scale);
      mesh.updateMatrixWorld(true);
      releaseMmdPhysics(this);
      throw e;
    }
  };
  proto._createWorld = function () {
    const lib = (globalThis as unknown as { Ammo: any }).Ammo;
    const config = new lib.btDefaultCollisionConfiguration();
    const dispatcher = new lib.btCollisionDispatcher(config);
    const broadphase = new lib.btDbvtBroadphase();
    const solver = new lib.btSequentialImpulseConstraintSolver();
    const world = new lib.btDiscreteDynamicsWorld(dispatcher, broadphase, solver, config);
    // 多段裙摆和长发的关节链需要多几次求解才能稳定收敛。
    world.getSolverInfo().set_m_numIterations(PHY_SOLVER_ITERATIONS);
    this._ammoParts = { config, dispatcher, broadphase, solver };
    return world;
  };
  const OrigInfo = ammo.btRigidBodyConstructionInfo as new (
    mass: number, state: object, shape: object, inertia: object,
  ) => object;
  function InfoWrapped(this: object, mass: number, state: object, shape: object, inertia: object) {
    const info = new OrigInfo(mass, state, shape, inertia);
    trackedBodyInfos.add(info);
    return info;
  }
  InfoWrapped.prototype = OrigInfo.prototype;
  ammo.btRigidBodyConstructionInfo = InfoWrapped;
}

/** 卸掉一套刚体。不销毁的话，wasm 堆（约 64MB）换几次模型就会耗尽，下一步初始化直接失败。 */
function releaseMmdPhysics(physics: MMDPhysics | null) {
  if (!physics) return;
  const handle = physics as PhysicsHandle;
  const world = physics.world as {
    removeConstraint?: (c: object) => void;
    removeRigidBody?: (b: object) => void;
  } | null;
  for (const c of physics.constraints as Array<{ constraint?: object | null }>) {
    const ct = c.constraint as object | null;
    if (!ct) continue;
    try { world?.removeConstraint?.(ct); } catch { /* */ }
    ammoDestroy(ct);
    c.constraint = null;
  }
  for (const b of physics.bodies) {
    ammoDestroy(b.boneOffsetForm);
    ammoDestroy(b.boneOffsetFormInverse);
    b.boneOffsetForm = null as unknown as object;
    b.boneOffsetFormInverse = null as unknown as object;
    const body = b.body as {
      getCollisionShape?: () => object;
      getMotionState?: () => object;
    } | null;
    if (!body) continue;
    let shape: object | null = null;
    let state: object | null = null;
    try { shape = body.getCollisionShape?.() ?? null; } catch { /* */ }
    try { state = body.getMotionState?.() ?? null; } catch { /* */ }
    try { world?.removeRigidBody?.(body); } catch { /* */ }
    ammoDestroy(body);
    ammoDestroy(shape);
    ammoDestroy(state);
    b.body = null as unknown as object;
  }
  const manager = physics.manager;
  if (manager) {
    for (const t of manager.transforms) ammoDestroy(t);
    for (const q of manager.quaternions) ammoDestroy(q);
    for (const v of manager.vector3s) ammoDestroy(v);
    manager.transforms = [];
    manager.quaternions = [];
    manager.vector3s = [];
  }
  ammoDestroy(world);
  const parts = handle._ammoParts;
  if (parts) {
    ammoDestroy(parts.solver);
    ammoDestroy(parts.broadphase);
    ammoDestroy(parts.dispatcher);
    ammoDestroy(parts.config);
    handle._ammoParts = null;
  }
  (physics as { world: object | null }).world = null;
  physics.bodies = [];
  physics.constraints = [];
  for (const info of trackedBodyInfos) ammoDestroy(info);
  trackedBodyInfos.clear();
}

/** 1080p @ 2x；更高分辨率不再叠 DPR，避免 4K 开 2x 吃掉上百 MB 显存 */
const PIXEL_BUDGET = 1920 * 1080 * 4;

function distToSeg(px: number, py: number, ax: number, ay: number, bx: number, by: number) {
  const abx = bx - ax;
  const aby = by - ay;
  const len2 = abx * abx + aby * aby || 1;
  const t = Math.max(0, Math.min(1, ((px - ax) * abx + (py - ay) * aby) / len2));
  return Math.hypot(px - (ax + abx * t), py - (ay + aby * t));
}

function fitPixelRatio(cap: number, w: number, h: number) {
  const want = Math.min(window.devicePixelRatio || 1, Math.max(1, cap || 1));
  const area = Math.max(1, w * h);
  return Math.max(1, Math.min(want, Math.sqrt(PIXEL_BUDGET / area)));
}

function loseCanvas(canvas: HTMLCanvasElement) {
  try {
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  } catch { /* 上下文已经没了 */ }
  canvas.remove();
}

function disposeGpu(root: THREE.Object3D) {
  const seen = new Set<THREE.Texture>();
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.geometry?.dispose();
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const mat of mats) {
      if (!mat) continue;
      for (const v of Object.values(mat)) {
        const tex = v as THREE.Texture | undefined;
        if (tex && tex.isTexture && !seen.has(tex)) {
          seen.add(tex);
          tex.dispose();
        }
      }
      mat.dispose();
    }
  });
}

export interface ModelInfo {
  url: string;
  format: string;
  morphNames: string[];
  supportsVmd: boolean;
  supportsPbr?: boolean;
  fittingParts?: { label: string; visible: boolean }[];
}

export interface ExternalStageController {
  playShot(id: CamShotId): void;
  goToStand(slot: StandSlot): void;
  setEmotion?(emotion: EmotionKey, intensity: number): void;
}

/** 舞台插件：动捕 / 塔罗等通过 use() 接入，舞台本身不依赖具体实现。 */
export interface StagePlugin {
  id?: string;
  /** PMX：摆臂 / 物理之前的 T-pose。 */
  onTPose?(root: THREE.Object3D, vrm: VRM | null): void;
  onAvatarReady?(root: THREE.Object3D, avatar: Avatar, vrm: VRM | null): void;
  onAvatarUnload?(): void;
  onMotionWillPlay?(): void;
  /** 每帧：只动插件自己的物体，不要驱动骨骼。 */
  onFrame?(dt: number): void;
  /** 返回 true 表示本帧骨骼已由插件驱动，跳过闲置 / VMD。 */
  applyPose?(): boolean;
}

/**
 * 3D 舞台门面：渲染循环、模型加载、物理、各控制器的统一入口。
 * UI 层只与本类交互，不直接触碰 three.js 对象。
 */
export class Stage {
  readonly expr = new ExpressionController();
  readonly idle = new IdleAnimator();
  readonly lipsync = new Lipsync();
  readonly motion = new MotionPlayer();
  readonly bgm = new BgmPlayer();
  readonly stand = new StandController();
  private bgmGen = 0;
  /** 舞+歌正在播：说话 / 走路 / 闲时动作不许把歌掐掉 */
  private _danceLive = false;
  private danceRequest = 0;

  get danceReservation() {
    return this.danceRequest;
  }

  get danceLive() {
    return this._danceLive;
  }
  /** 当前站位走动是否由本层发起的走路 VMD（到位后只停这一条） */
  private walkLocUrl = '';
  private walkLocActive = false;
  /** 表演导演：状态机 + 情绪衰减 + 视线 + 语音微表演 + 空闲丰富化 */
  readonly director = new PerformanceDirector({
    expr: this.expr, lipsync: this.lipsync, motion: this.motion,
  });

  constructor() {
    this.director.playIdleMotion = (url) => {
      if (this._danceLive) return;
      void this.playMotion(url, { once: true });
    };
  }

  onModelReady: ((info: ModelInfo) => void) | null = null;

  private renderer!: THREE.WebGLRenderer;
  private composer: EffectComposer | null = null;
  private fxaaPass: ShaderPass | null = null;
  private outputPass: OutputPass | null = null;
  private environmentTarget: THREE.WebGLRenderTarget | null = null;
  private scene!: THREE.Scene;
  private camera!: THREE.PerspectiveCamera;
  private controls!: OrbitControls;
  private camRig!: CameraRig;
  private keyLight!: THREE.DirectionalLight;
  private startupFill!: THREE.DirectionalLight;
  private rimLight!: THREE.DirectionalLight;
  private ambient!: THREE.AmbientLight;
  private ground!: THREE.Mesh<THREE.CircleGeometry, THREE.MeshStandardMaterial>;
  private contact?: StageContact;
  private gestureProps?: GestureProps;
  private gestureFace?: GestureFace;
  private platform: THREE.Group | null = null;
  private platformSpin: { obj: THREE.Object3D; speed: number }[] = [];
  private platformOpts = {
    show: true, color: '#232342', glow: '#5b5bd6', style: 'classic',
    texture: '', opacity: 1,
  };
  /** 台面贴图缓存（跨重建复用，卸载时不随 platform 一起 dispose） */
  private platformTexCache = new Map<string, THREE.Texture>();
  private clock = new THREE.Clock();

  private avatar: Avatar | null = null;
  private modelRoot: THREE.Object3D | null = null;
  private vrm: VRM | null = null;
  private physics: MMDPhysics | null = null;
  private physicsHeld: MMDPhysics | null = null;
  private physicsGen = 0;
  private physicsAfterFirstFrame = false;
  /** 物理库会改 mesh 的缩放和 parent，抛错前先记下，用来改回去 */
  /** 开物理之前的姿势。初始化或步进失败时拉回来，避免骨骼停在被拉大的位置。 */
  private modelKind = '';
  private headAuditActive = false;
  private reviewCameraActive = false;
  private reviewPosePaused = false;
  private reviewPhysics = false;
  private framingSample: { root: THREE.Object3D; time: number; points: THREE.Vector3[]; size: CamShotId } | null = null;
  private framingElapsed = 0;
  private framingClipped = 0;
  private framingSpeed = 0;
  private lastAutomaticCutAt = 0;
  private framingBones: { root: THREE.Object3D; limbs: THREE.Object3D[] } | null = null;
  private automaticFrame: { size: CamShotId; move?: CamShotId; onChange?: (move?: CamShotId, size?: CamShotId) => void; recovered: boolean } | null = null;
  private danceCamera: ReturnType<typeof createDanceCamera> = null;
  private danceCameraOwned = false;

  get danceCameraActive() {
    return this._danceLive && this.danceCameraOwned;
  }
  private phyAcc = 0;
  private physicsBones: PhysicsBone[] = [];
  private physicsRenderRotation = new THREE.Quaternion();
  private physicsRenderOffset = new THREE.Vector3();
  private physicsResetPending = false;
  private disposed = false;
  /** 每次拆掉画布加一，旧的渲染循环看到对不上就停 */
  private loopGen = 0;
  private presentationPaused = false;

  setPresentationPaused(paused: boolean) {
    if (this.presentationPaused === paused) return;
    this.presentationPaused = paused;
    const generation = ++this.loopGen;
    if (!paused && this.renderer && !this.disposed && this.pageVisible) {
      requestAnimationFrame(() => {
        if (generation !== this.loopGen || this.disposed || !this.pageVisible) return;
        this.clock.getDelta();
        this.animate();
      });
    }
  }
  private loadSeq = 0;
  private cancelPmxParse?: () => void;
  private nextFrameAt = 0;
  private magnoliaMaterials: MagnoliaMaterials | null = null;
  private bgSeq = 0;
  private bgFailed = false;
  private bgUrl = '';
  private bgTex: THREE.Texture | null = null;
  private plugins: StagePlugin[] = [];
  private ammoReady: Promise<unknown> | null = null;
  private pageVisible = true;
  private host: HTMLElement | null = null;
  private resizeObserver: ResizeObserver | null = null;
  private onVis: (() => void) | null = null;

  private quality: QualityOptions = { physics: false, pixelRatioCap: 2, lightLevel: 1 };
  // 当前模型类型的灯光基准值，乘以 lightLevel 得到实际强度
  private lightBase = { key: 1.8, rim: 1.0, amb: 0.9 };
  private lighting = readLighting();
  private characterLighting = new CharacterLighting();
  /** 桌宠：整屏透明，人物缩小，在画面里走动 */
  private petMode = false;
  private petHeld = false;
  private petGrabOffset = 0;
  private petGrabOffsetY = 0;
  private petNextWalk = 0;
  private petWatchAlong = false;
  private petEdgeSide: 'left' | 'right' | 'top' | 'bottom' | null = null;
  private petPath: { x: number; y: number }[] = [];
  private petRay = new THREE.Vector3();
  private petTmp = new THREE.Vector3();
  /** 归一化站位（-1..1）。模型还没好时先攒着，好了再放回去。 */
  private petSpot: { x: number; y: number } | null = null;
  private petSpotReady = false;
  private petPlaced = false;
  private petSpotClock = 0;
  private lastSpotKey = '';
  private static readonly PET_SHOTS: CamShotId[] = ['threeQ', 'full'];
  private raycaster = new THREE.Raycaster();
  private pointerNdc = new THREE.Vector2();
  /** 景别白名单：塔罗等玩法期间只许这些身位，空则不限制 */
  private _camSizeLock: CamShotId[] | null = null;

  get camSizeLock(): CamShotId[] | null {
    return this.petMode ? Stage.PET_SHOTS : this._camSizeLock;
  }

  set camSizeLock(value: CamShotId[] | null) {
    this._camSizeLock = value;
    if (value?.length && this.danceCamera) {
      this.danceCamera = null;
      this.automaticFrame = null;
    }
  }

  use(plugin: StagePlugin) {
    if (plugin.id) {
      const prev = this.plugins.filter((p) => p.id === plugin.id);
      this.plugins = this.plugins.filter((p) => p.id !== plugin.id);
      for (const old of prev) {
        const drop = (old as StagePlugin & { dispose?: () => void }).dispose;
        if (!drop) continue;
        try { drop.call(old); } catch { /* 换掉旧插件时清掉它留在场景里的牌 */ }
      }
    }
    this.plugins.push(plugin);
  }

  unuse(id: string) {
    const gone = this.plugins.filter((p) => p.id === id);
    this.plugins = this.plugins.filter((p) => p.id !== id);
    for (const p of gone) p.onAvatarUnload?.();
  }

  private emit<K extends Exclude<keyof StagePlugin, 'id'>>(
    name: K,
    ...args: StagePlugin[K] extends ((...a: infer A) => unknown) | undefined ? A : never
  ) {
    for (const p of this.plugins) {
      const fn = p[name] as ((...a: typeof args) => unknown) | undefined;
      if (!fn) continue;
      try {
        fn(...args);
      } catch (err) {
        console.error('[stage]', name, err);
      }
    }
  }

  private applyPluginPose(): boolean {
    for (const p of this.plugins) {
      if (p.applyPose?.()) return true;
    }
    return false;
  }

  /** 返回 true 表示旧画布已经拆掉、这次是重建，调用方需要重新加载模型 */
  init(container: HTMLElement): boolean {
    if (this.renderer && !this.disposed && this.renderer.domElement.isConnected) {
      if (this.host !== container) {
        container.appendChild(this.renderer.domElement);
        this.host = container;
      }
      return false;
    }
    const rebuilt = !!this.renderer || this.disposed;
    container.querySelectorAll('canvas').forEach((node) => loseCanvas(node as HTMLCanvasElement));
    this.releaseGl();
    this.disposed = false;
    this.pageVisible = document.visibilityState !== 'hidden';
    this.host = container;
    this.petMode = document.documentElement.classList.contains('is-pet');
    if (this.petMode) void this.preloadPetSpot();
    const cap = this.petMode ? Math.min(2, this.quality.pixelRatioCap) : this.quality.pixelRatioCap;
    const dpr = fitPixelRatio(cap, container.clientWidth, container.clientHeight);
    this.renderer = new THREE.WebGLRenderer({
      antialias: !this.petMode,
      alpha: this.petMode,
      premultipliedAlpha: true,
      preserveDrawingBuffer: false,
      stencil: false,
    });
    this.renderer.setPixelRatio(dpr);
    this.renderer.setSize(container.clientWidth, container.clientHeight);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    if (this.petMode) {
      this.renderer.setClearColor(0x000000, 0);
      this.renderer.domElement.style.background = 'transparent';
    }
    container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.scene.background = this.petMode ? null : new THREE.Color(0x141420);
    this.scene.fog = this.petMode ? null : new THREE.Fog(0x141420, 6, 14);
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const room = new RoomEnvironment();
    this.environmentTarget = pmrem.fromScene(room, 0.04);
    this.scene.environment = this.environmentTarget.texture;
    this.scene.environmentIntensity = 0.45;
    room.dispose();
    pmrem.dispose();

    this.camera = new THREE.PerspectiveCamera(
      30, container.clientWidth / container.clientHeight, 0.1, 50);
    this.camera.position.set(0, 1.3, 3.6);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.addEventListener('start', () => {
      if (!this.danceCameraActive) return;
      this.danceCamera = null;
      this.automaticFrame = null;
    });
    this.controls.enableDamping = true;
    this.controls.target.set(0, 0.95, 0);
    this.controls.minDistance = 0.35;
    this.controls.maxDistance = 8;

    this.camRig = new CameraRig(this.camera, this.controls);
    if (this.petMode) {
      this.composer = new EffectComposer(this.renderer);
      this.composer.addPass(new CharacterLightingPass(this.scene, this.camera, this.characterLighting));
      this.fxaaPass = new ShaderPass(FXAAShader);
      this.composer.addPass(this.fxaaPass);
      this.outputPass = new OutputPass();
      this.composer.addPass(this.outputPass);
      this.applyPixelRatio();
    }

    // 灯光：主光 + 环境光 + 蓝色轮廓光
    // 环境光用中性白，避免给贴图罩上色偏；氛围感交给轮廓光
    this.keyLight = new THREE.DirectionalLight(0xffffff, 1.8);
    this.keyLight.position.set(1.2, 2.2, 2.5);
    this.keyLight.castShadow = true;
    this.keyLight.shadow.mapSize.set(this.petMode ? 1024 : 2048, this.petMode ? 1024 : 2048);
    this.keyLight.shadow.camera.left = -2.4;
    this.keyLight.shadow.camera.right = 2.4;
    this.keyLight.shadow.camera.top = 2.4;
    this.keyLight.shadow.camera.bottom = -2.4;
    this.keyLight.shadow.camera.near = 0.1;
    this.keyLight.shadow.camera.far = 8;
    this.keyLight.shadow.camera.updateProjectionMatrix();
    this.keyLight.shadow.bias = -0.00015;
    this.keyLight.shadow.normalBias = 0.015;
    this.scene.add(this.keyLight);
    this.ambient = new THREE.AmbientLight(0xffffff, 0.9);
    this.scene.add(this.ambient);
    this.rimLight = new THREE.DirectionalLight(0x7788ff, 1.0);
    this.rimLight.position.set(-2, 1.6, -2.5);
    this.scene.add(this.rimLight);
    this.startupFill = new THREE.DirectionalLight(0xffe8da, 0.28);
    this.startupFill.position.set(0.9, 0.65, 3);
    this.scene.add(this.startupFill);
    this.applyLights();

    // 远景地面（纯色背景模式下与背景色融合），下沉到舞台底座下沿
    this.ground = new THREE.Mesh(
      new THREE.CircleGeometry(4.5, 64),
      new THREE.MeshStandardMaterial({ color: 0x232342, roughness: 0.95 })
    );
    this.ground.rotation.x = -Math.PI / 2;
    this.ground.position.y = -0.08;
    this.ground.receiveShadow = true;
    this.scene.add(this.ground);
    if (this.petMode) this.ground.visible = false;

    this.buildPlatform();

    this.resizeObserver = new ResizeObserver(() => {
      const w = container.clientWidth || window.innerWidth;
      const h = container.clientHeight || window.innerHeight;
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.applyPixelRatio();
      this.renderer.setSize(w, h);
      this.syncPostProcessingSize(w, h);
      if (this.petMode) this.layoutPetDesk();
    });
    this.resizeObserver.observe(container);
    this.onVis = () => {
      const vis = document.visibilityState !== 'hidden';
      if (vis && !this.pageVisible) {
        this.pageVisible = true;
        this.clock.getDelta();
        this.animate();
      } else {
        this.pageVisible = vis;
      }
    };
    document.addEventListener('visibilitychange', this.onVis);

    if (this.petMode) {
      this.clearPetBackdrop();
      this.controls.enabled = false;
      this.layoutPetDesk();
    }

    this.animate();
    return rebuilt;
  }

  setQuality(opts: Partial<QualityOptions>) {
    const wantPhysics = opts.physics;
    Object.assign(this.quality, opts);
    if (opts.pbr !== undefined) this.magnoliaMaterials?.enable(opts.pbr);
    if (opts.pbr !== undefined && this.magnoliaMaterials && this.lighting.enabled) {
      this.refreshCharacterLighting();
    }
    this.applyPixelRatio();
    this.applyLights();
    if (wantPhysics === false) {
      this.detachPhysics();
    } else if (wantPhysics === true && !this.physicsAfterFirstFrame) {
      void this.attachPhysics();
    }
  }

  private applyPixelRatio() {
    if (!this.renderer || !this.host) return;
    const w = this.host.clientWidth || window.innerWidth;
    const h = this.host.clientHeight || window.innerHeight;
    const cap = this.petMode ? Math.min(2, this.quality.pixelRatioCap) : this.quality.pixelRatioCap;
    const dpr = fitPixelRatio(cap, w, h);
    this.renderer.setPixelRatio(dpr);
    this.composer?.setPixelRatio(dpr);
    this.syncPostProcessingSize(w, h);
  }

  private syncPostProcessingSize(w: number, h: number) {
    this.composer?.setSize(w, h);
    const dpr = this.renderer.getPixelRatio();
    this.fxaaPass?.uniforms.resolution.value.set(1 / Math.max(1, w * dpr), 1 / Math.max(1, h * dpr));
  }

  private applyLights() {
    if (!this.keyLight) return;
    const startup = this.lighting.enabled && this.lighting.preset === 'startup';
    applyCharacterLights(
      this.keyLight, this.rimLight, this.ambient, this.lightBase, this.quality.lightLevel || 1,
      this.lighting.enabled ? this.lighting.profile : undefined,
      this.lighting.enabled ? this.lighting.preset : undefined,
    );
    this.startupFill.visible = startup;
    this.scene.environmentIntensity = startup ? 0.22 : 0.45;
    this.magnoliaMaterials?.setReflectionScale(startup ? 0.55 : 1);
  }

  setCharacterLighting(next: LightingSettings) {
    const previous = this.lighting;
    this.lighting = next;
    this.applyLights();
    if (previous.enabled !== next.enabled ||
        previous.profile.toon !== next.profile.toon ||
        previous.profile.outline !== next.profile.outline) {
      this.refreshCharacterLighting();
    }
  }

  private refreshCharacterLighting() {
    this.characterLighting.attach(this.modelRoot, this.lighting.enabled ? this.lighting.profile : undefined);
  }

  /** 配置舞台底座：显隐、台面颜色、发光环颜色、风格、台面贴图、不透明度。改任何一项都整体重建（几何量很小） */
  setStagePlatform(opts: {
    show?: boolean; color?: string; glow?: string; style?: string;
    texture?: string; opacity?: number;
  }) {
    const keys = Object.keys(opts) as (keyof typeof opts)[];
    if (keys.every(key => Object.is(this.platformOpts[key], opts[key])) &&
        (!this.platformOpts.texture || this.platformTexCache.has(this.platformOpts.texture))) return;
    Object.assign(this.platformOpts, opts);
    if (this.scene) this.buildPlatform();
  }

  /** 取台面贴图（带缓存；three 会在图片加载完成后自动刷新材质） */
  private getPlatformTexture(url: string): THREE.Texture {
    let tex = this.platformTexCache.get(url);
    if (!tex) {
      const pending = new THREE.TextureLoader().load(url, undefined, undefined, () => {
        if (this.platformTexCache.get(url) !== pending) return;
        this.platformTexCache.delete(url);
        this.platform?.traverse((object) => {
          const mesh = object as THREE.Mesh;
          if (!mesh.isMesh) return;
          const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
          for (const material of materials) {
            const surface = material as THREE.MeshStandardMaterial;
            if (surface.map !== pending) continue;
            surface.map = null;
            surface.color.set(this.platformOpts.color);
            surface.needsUpdate = true;
          }
        });
        pending.dispose();
      });
      tex = pending;
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 4;
      this.platformTexCache.set(url, tex);
    }
    return tex;
  }

  private disposePlatform() {
    if (!this.platform) return;
    const cached = new Set(this.platformTexCache.values());
    this.platform.traverse((o: any) => {
      o.geometry?.dispose?.();
      const m = o.material;
      const kill = (x: any) => {
        if (x.map && !cached.has(x.map)) x.map.dispose?.();
        x.dispose?.();
      };
      if (Array.isArray(m)) m.forEach(kill);
      else if (m) kill(m);
    });
    this.scene.remove(this.platform);
    this.platform = null;
    this.platformSpin = [];
  }

  /**
   * 圆形舞台底座：10 种风格。台面上沿统一在 y=0（角色脚底），
   * 部分风格带缓慢旋转的装饰元素（见 platformSpin）。
   */
  private buildPlatform() {
    this.disposePlatform();
    const g = new THREE.Group();
    this.platform = g;
    g.visible = this.petMode ? false : this.platformOpts.show;
    this.ground.position.y = g.visible ? -.08 : 0;

    const base = new THREE.Color(this.platformOpts.color);
    const glow = new THREE.Color(this.platformOpts.glow);
    // 整体不透明度：<1 时所有主体/发光材质都按比例变透明，让底座融进背景
    const OP = Math.min(1, Math.max(0.1, this.platformOpts.opacity ?? 1));
    const fade = (m: THREE.Material, k = 1) => {
      if (OP < 1) { m.transparent = true; m.opacity = OP * k; }
      return m;
    };
    const baseMat = (rough = 0.55, metal = 0.25, color: THREE.Color = base) =>
      fade(new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal })) as THREE.MeshStandardMaterial;
    const glowMat = () => fade(new THREE.MeshBasicMaterial({ color: glow })) as THREE.MeshBasicMaterial;
    const haloMat = (opacity = 0.22) => new THREE.MeshBasicMaterial({
      color: glow, transparent: true, opacity: opacity * OP,
      blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
    });
    // 台面贴图材质（未设置贴图时为 null）
    const topTex = this.platformOpts.texture ? this.getPlatformTexture(this.platformOpts.texture) : null;
    const topMat = (rough = 0.5, metal = 0.15) => topTex
      ? fade(new THREE.MeshStandardMaterial({ map: topTex, roughness: rough, metalness: metal })) as THREE.MeshStandardMaterial
      : null;
    // 台面圆盘：上沿在 y=0。textured=true 且设置了贴图时，顶面贴图、侧/底保持主体材质
    const disc = (rTop: number, rBottom: number, h: number, mat: THREE.Material,
                  segments = 96, topY = 0, textured = false) => {
      const top = textured ? topMat() : null;
      const material = top ? [mat, top, mat] : mat;
      const m = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBottom, h, segments), material as any);
      m.position.y = topY - h / 2;
      g.add(m);
      return m;
    };
    // 平放的发光圆环（大半径 r、管径 tube）
    const rim = (r: number, tube = 0.014, y = -0.004, radialSegments = 128) => {
      const m = new THREE.Mesh(new THREE.TorusGeometry(r, tube, 12, radialSegments), glowMat());
      m.rotation.x = -Math.PI / 2;
      m.position.y = y;
      g.add(m);
      return m;
    };
    // 地面光晕环
    const halo = (r0: number, r1: number, opacity = 0.22) => {
      const m = new THREE.Mesh(new THREE.RingGeometry(r0, r1, 96), haloMat(opacity));
      m.rotation.x = -Math.PI / 2;
      m.position.y = -0.075;
      g.add(m);
      return m;
    };
    const spin = (obj: THREE.Object3D, speed: number) => this.platformSpin.push({ obj, speed });

    switch (this.platformOpts.style) {
      case 'double': { // 双层舞台：大小两层圆台
        disc(1.25, 1.3, 0.07, baseMat(), 96, 0, true);
        disc(1.85, 1.9, 0.05, baseMat(0.7, 0.15), 96, -0.07);
        rim(1.3);
        rim(1.9, 0.012, -0.073);
        halo(1.95, 2.4);
        this.stand.setRadius(1.25);
        break;
      }
      case 'magic': { // 魔法阵：薄盘 + 旋转的符文刻度与三角环
        disc(1.6, 1.6, 0.02, baseMat(0.8, 0.05), 96, 0, true);
        rim(1.55, 0.012, -0.002);
        const inner = rim(1.05, 0.01, -0.002);
        spin(inner, 0.3);
        const runes = new THREE.Group();
        for (let i = 0; i < 16; i++) {
          const tick = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.006, 0.035), glowMat());
          const a = (i / 16) * Math.PI * 2;
          tick.position.set(Math.cos(a) * 1.3, 0.004, Math.sin(a) * 1.3);
          tick.rotation.y = -a;
          runes.add(tick);
        }
        g.add(runes);
        spin(runes, -0.2);
        const tri = new THREE.Mesh(new THREE.RingGeometry(1.22, 1.26, 3), haloMat(0.5));
        tri.rotation.x = -Math.PI / 2;
        tri.position.y = 0.002;
        g.add(tri);
        spin(tri, 0.15);
        halo(1.62, 2.1);
        this.stand.setRadius(1.6);
        break;
      }
      case 'crystal': { // 水晶棱台：六棱柱 + 六边形发光棱线
        const m = disc(1.45, 1.65, 0.14, new THREE.MeshStandardMaterial({
          color: base, roughness: 0.15, metalness: 0.1, transparent: true, opacity: 0.92 * OP,
        }), 6, 0, true);
        m.rotation.y = Math.PI / 6;
        const hex = rim(1.58, 0.015, -0.004, 6);
        hex.rotation.z = Math.PI / 6;
        halo(1.7, 2.15);
        this.stand.setRadius(1.45);
        break;
      }
      case 'tech': { // 科幻光环:金属盘 + 同心环与旋转刻度
        disc(1.6, 1.65, 0.06, baseMat(0.3, 0.6), 96, 0, true);
        rim(1.6, 0.012, -0.002);
        for (const [r0, r1] of [[1.15, 1.19], [0.35, 0.38]] as const) {
          const ring = new THREE.Mesh(new THREE.RingGeometry(r0, r1, 96), glowMat());
          ring.rotation.x = -Math.PI / 2;
          ring.position.y = 0.002;
          g.add(ring);
        }
        const ticks = new THREE.Group();
        for (let i = 0; i < 24; i++) {
          const tick = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.004, 0.1), glowMat());
          const a = (i / 24) * Math.PI * 2;
          tick.position.set(Math.cos(a) * 1.4, 0.003, Math.sin(a) * 1.4);
          tick.rotation.y = -a;
          ticks.add(tick);
        }
        g.add(ticks);
        spin(ticks, 0.25);
        halo(1.68, 2.1);
        this.stand.setRadius(1.6);
        break;
      }
      case 'lotus': { // 莲花宝座：中心台 + 两圈花瓣
        disc(1.15, 1.25, 0.09, baseMat(0.5, 0.15), 96, 0, true);
        const petalMat = baseMat(0.45, 0.1, base.clone().lerp(new THREE.Color(0xffffff), 0.28));
        const addPetals = (count: number, r: number, y: number, tilt: number, scale: number) => {
          for (let i = 0; i < count; i++) {
            const petal = new THREE.Mesh(new THREE.SphereGeometry(0.5, 20, 14), petalMat);
            petal.scale.set(scale, 0.12, 0.5 * scale);
            const a = (i / count) * Math.PI * 2;
            petal.position.set(Math.cos(a) * r, y, Math.sin(a) * r);
            petal.rotation.y = -a + Math.PI / 2;
            petal.rotation.x = tilt;
            g.add(petal);
          }
        };
        addPetals(12, 1.32, -0.05, 0.28, 0.52);
        addPetals(8, 1.05, -0.02, 0.5, 0.45);
        rim(1.2, 0.012);
        halo(1.55, 2.0);
        this.stand.setRadius(1.15);
        break;
      }
      case 'orbit': { // 星环轨道：中心盘 + 两条倾斜旋转的光环
        disc(1.35, 1.4, 0.07, baseMat(), 96, 0, true);
        rim(1.35);
        for (const [tiltZ, speed] of [[0.18, 0.45], [-0.14, -0.3]] as const) {
          const wrap = new THREE.Group();
          const ring = new THREE.Mesh(new THREE.TorusGeometry(1.85, 0.012, 10, 128), glowMat());
          ring.rotation.x = -Math.PI / 2;
          wrap.add(ring);
          wrap.rotation.z = tiltZ;
          wrap.position.y = 0.15;
          g.add(wrap);
          spin(wrap, speed);
        }
        halo(1.45, 1.9);
        this.stand.setRadius(1.35);
        break;
      }
      case 'minimal': { // 极简光环：超薄暗盘 + 一圈细光环
        disc(1.5, 1.5, 0.015, baseMat(0.85, 0.05), 96, 0, true);
        rim(1.5, 0.01, -0.003);
        halo(1.55, 2.05, 0.15);
        this.stand.setRadius(1.5);
        break;
      }
      case 'vinyl': { // 黑胶唱片：缓慢旋转的盘面 + 音纹 + 中心标签
        const record = new THREE.Group();
        const bodyTop = topMat(0.35, 0.2);
        const body = new THREE.Mesh(
          new THREE.CylinderGeometry(1.6, 1.6, 0.05, 96),
          bodyTop ? [baseMat(0.35, 0.2), bodyTop, baseMat(0.35, 0.2)] : baseMat(0.35, 0.2));
        body.position.y = -0.025;
        record.add(body);
        const grooveMat = new THREE.MeshBasicMaterial({
          color: 0x000000, transparent: true, opacity: 0.45, depthWrite: false,
        });
        for (const r of [0.75, 0.95, 1.15, 1.3, 1.45]) {
          const groove = new THREE.Mesh(new THREE.RingGeometry(r, r + 0.015, 96), grooveMat);
          groove.rotation.x = -Math.PI / 2;
          groove.position.y = 0.002;
          record.add(groove);
        }
        const label = new THREE.Mesh(
          new THREE.CylinderGeometry(0.5, 0.5, 0.054, 48), baseMat(0.6, 0, glow));
        label.position.y = -0.024;
        record.add(label);
        g.add(record);
        spin(record, 0.6);
        rim(1.62, 0.012, -0.002);
        halo(1.68, 2.1);
        this.stand.setRadius(1.6);
        break;
      }
      case 'disco': { // 迪斯科舞池：棋盘格台面（台面色 × 发光色）；设置了贴图时优先用贴图
        let top = topMat(0.4, 0.1);
        if (!top) {
          const canvas = document.createElement('canvas');
          canvas.width = canvas.height = 256;
          const ctx = canvas.getContext('2d')!;
          const c1 = '#' + base.getHexString();
          const c2 = '#' + glow.getHexString();
          for (let i = 0; i < 8; i++) {
            for (let j = 0; j < 8; j++) {
              ctx.fillStyle = (i + j) % 2 ? c1 : c2;
              ctx.fillRect(i * 32, j * 32, 32, 32);
            }
          }
          const tex = new THREE.CanvasTexture(canvas);
          tex.colorSpace = THREE.SRGBColorSpace;
          top = fade(new THREE.MeshStandardMaterial({
            map: tex, roughness: 0.4, metalness: 0.1,
          })) as THREE.MeshStandardMaterial;
        }
        const floor = new THREE.Mesh(
          new THREE.CylinderGeometry(1.6, 1.65, 0.06, 48), [baseMat(), top, baseMat()]);
        floor.position.y = -0.03;
        g.add(floor);
        rim(1.62, 0.012, -0.002);
        halo(1.68, 2.15);
        this.stand.setRadius(1.6);
        break;
      }
      default: { // classic 经典圆盘
        disc(1.6, 1.66, 0.08, baseMat(), 96, 0, true);
        rim(1.6);
        halo(1.63, 2.4);
        this.stand.setRadius(1.6);
        break;
      }
    }

    this.scene.add(g);
    g.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (mesh.isMesh && (Array.isArray(mesh.material) ? mesh.material : [mesh.material])
          .some(material => material instanceof THREE.MeshStandardMaterial)) {
        mesh.receiveShadow = true;
      }
    });
  }

  /**
   * 更换背景：纯色 或 图片（预设场景/自定义 dataURL）。
   * 图片模式关闭景深雾、隐藏远景地面，只保留圆形舞台底座悬浮在场景前。
   */
  /** 桌宠清掉纯色、雾、地面和底座，让窗口透明处露出桌面 */
  private clearPetBackdrop() {
    if (!this.scene) return;
    this.scene.background = null;
    this.scene.fog = null;
    if (this.ground) this.ground.visible = false;
    if (this.platform) this.platform.visible = false;
    this.renderer?.setClearColor(0x000000, 0);
  }

  setBackground(color: string, imageUrl?: string | null) {
    if (!this.scene) return;
    if (this.petMode) {
      this.clearPetBackdrop();
      return;
    }
    const url = imageUrl || '';
    window.dispatchEvent(new CustomEvent('xiaokeai:stage-background', { detail: url }));
    if (url) {
      if (url === this.bgUrl && !this.bgFailed) return;
      this.bgUrl = url;
      this.bgFailed = false;
      const seq = ++this.bgSeq;
      if (!this.bgTex) this.applyBackdropColor(color);
      const load = (retry: boolean) => {
        if (seq !== this.bgSeq) return;
        new THREE.TextureLoader().load(url, (tex) => {
          if (seq !== this.bgSeq) {
            tex.dispose();
            return;
          }
          tex.colorSpace = THREE.SRGBColorSpace;
          this.dropBackgroundTex();
          this.bgTex = tex;
          this.scene.background = tex;
          this.scene.fog = null;
          this.ground.visible = false;
        }, undefined, () => {
          if (seq !== this.bgSeq) return;
          if (retry) setTimeout(() => load(false), 350);
          else this.bgFailed = true;
        });
      };
      load(true);
      return;
    }
    this.bgUrl = '';
    this.bgFailed = false;
    ++this.bgSeq;
    this.dropBackgroundTex();
    this.applyBackdropColor(color);
  }

  private applyBackdropColor(color: string) {
    const c = new THREE.Color(color || '#141420');
    this.scene.background = c;
    this.scene.fog = new THREE.Fog(c, 6, 14);
    // 地面颜色跟随背景：稍微提亮一点做出台面层次
    this.ground.visible = true;
    this.ground.material.color.copy(c).lerp(new THREE.Color(0xffffff), 0.08);
  }

  getBackgroundUrl() {
    return this.bgUrl || '';
  }

  private dropBackgroundTex() {
    if (!this.bgTex) return;
    if (this.scene?.background === this.bgTex) this.scene.background = null;
    this.bgTex.dispose();
    this.bgTex = null;
  }

  /** 加载模型（.pmx / .vrm / .glb），自动卸载旧模型 */
  async loadModel(url: string): Promise<ModelInfo> {
    if (this.disposed || !this.renderer) throw new Error('舞台画布尚未就绪，请重试');
    const ext = url.toLowerCase().split('?')[0].split('.').pop() ?? '';
    this.cancelPmxParse?.();
    const seq = ++this.loadSeq;

    if (ext === 'pmx') {
      const manager = new THREE.LoadingManager();
      manager.setURLModifier((u) => {
        if (!u || u.startsWith('data:')) return u;
        const hash = u.indexOf('#');
        const query = u.indexOf('?');
        let cut = u.length;
        if (hash >= 0) cut = Math.min(cut, hash);
        if (query >= 0) cut = Math.min(cut, query);
        const path = u.slice(0, cut).replace(/\\/g, '/');
        const tail = u.slice(cut);
        const encoded = path.split('/').map((seg) => {
          if (!seg) return seg;
          try {
            return encodeURIComponent(decodeURIComponent(seg));
          } catch {
            return encodeURIComponent(seg);
          }
        }).join('/');
        return encoded + tail;
      });
      manager.onError = (u) => {
        console.warn('MMD 贴图/附件加载失败，继续显示模型：', u);
      };
      const data = await this.parsePmx(manager.resolveURL(url));
      if (seq !== this.loadSeq) {
        throw new Error('已被更新的加载取代');
      }
      const loader = new MMDLoader(manager);
      const builder = loader.meshBuilder as {
        setCrossOrigin(value: string): void;
        build(data: object, resourcePath: string): THREE.SkinnedMesh;
      };
      builder.setCrossOrigin(loader.crossOrigin);
      const previewReady = new Promise<void>((resolve) => { manager.onLoad = resolve; });
      manager.itemStart(url);
      let mmd: THREE.SkinnedMesh;
      try {
        mmd = builder.build(data, url.slice(0, url.lastIndexOf('/') + 1));
      } finally {
        manager.itemEnd(url);
      }
      configureXiaokeaiFaceOverlays(mmd);
      const [materials] = await Promise.all([
        loadMagnoliaMaterials(mmd, url, this.scene.environment), previewReady,
      ]);
      if (seq === this.loadSeq) {
        const slots = Array.isArray(mmd.material) ? mmd.material : [mmd.material];
        for (const slot of slots as THREE.MeshToonMaterial[]) {
          if (slot.map) slot.map.colorSpace = THREE.SRGBColorSpace;
        }
        materials?.enable(this.quality.pbr !== false);
        try {
          await this.prepareModelFrame(mmd, seq);
        } catch (error) {
          materials?.dispose();
          disposeGpu(mmd);
          throw error;
        }
        materials?.enable(false);
      }
      if (seq !== this.loadSeq) {
        materials?.dispose();
        disposeGpu(mmd);
        throw new Error('已被更新的加载取代');
      }
      this.unloadModel();
      this.magnoliaMaterials = materials;
      return this.setupMMD(mmd, url);
    }

    const loaderMod = await import('three/examples/jsm/loaders/GLTFLoader.js');
    const loader = new loaderMod.GLTFLoader();
    let root: THREE.Object3D;
    if (ext === 'vrm') {
      const [{ VRMLoaderPlugin, VRMUtils }, { makeVRMAvatar }] = await Promise.all([
        import('@pixiv/three-vrm'),
        import('./avatar/vrm'),
      ]);
      loader.register((parser) => new VRMLoaderPlugin(parser));
      const gltf = await loader.loadAsync(url);
      if (seq !== this.loadSeq) {
        disposeGpu(gltf.scene);
        return Promise.reject(new Error('已被更新的加载取代'));
      }
      const vrm = gltf.userData.vrm as VRM;
      VRMUtils.removeUnnecessaryVertices(gltf.scene);
      if (typeof (VRMUtils as any).combineSkeletons === 'function') {
        (VRMUtils as any).combineSkeletons(gltf.scene);
      }
      VRMUtils.rotateVRM0(vrm); // VRM 0.x 模型转为面向镜头
      await this.prepareGltfFrame(gltf.scene, seq);
      this.unloadModel();
      this.avatar = makeVRMAvatar(vrm);
      this.vrm = vrm;
      root = vrm.scene;
      if (vrm.lookAt) vrm.lookAt.target = this.camera;
    } else {
      const gltf = await loader.loadAsync(url);
      if (seq !== this.loadSeq) {
        disposeGpu(gltf.scene);
        return Promise.reject(new Error('已被更新的加载取代'));
      }
      await this.prepareGltfFrame(gltf.scene, seq);
      this.unloadModel();
      this.avatar = makeMeshAvatar(gltf.scene, GLB_BONES, GLB_MORPHS, gltf.animations);
      root = gltf.scene;
    }
    // 非 MMD 模型的灯光基准
    this.lightBase = { key: 1.8, rim: 1.0, amb: 0.9 };
    this.applyLights();
    return this.finishSetup(root, url, ext, true);
  }

  private parsePmx(url: string): Promise<object> {
    return new Promise((resolve, reject) => {
      const worker = new Worker(new URL('./pmx.worker.ts', import.meta.url), { type: 'module' });
      const finish = () => {
        worker.terminate();
        this.cancelPmxParse = undefined;
      };
      this.cancelPmxParse = () => {
        finish();
        reject(new Error('已被更新的加载取代'));
      };
      worker.onmessage = ({ data }) => {
        finish();
        if (data.error) reject(new Error(data.error));
        else resolve(data.model);
      };
      worker.onerror = (event) => {
        finish();
        reject(new Error(event.message || 'PMX worker failed'));
      };
      worker.onmessageerror = () => {
        finish();
        reject(new Error('PMX worker result could not be read'));
      };
      worker.postMessage(new URL(url, location.href).href);
    });
  }

  private async prepareGltfFrame(root: THREE.Object3D, seq: number) {
    try {
      await this.prepareModelFrame(root, seq);
    } catch (error) {
      disposeGpu(root);
      throw error;
    }
  }

  private async prepareModelFrame(root: THREE.Object3D, seq: number) {
    const ensureCurrent = () => {
      if (seq !== this.loadSeq) throw new Error('已被更新的加载取代');
    };
    const textures = new Set<THREE.Texture>();
    root.traverse((object) => {
      const mesh = object as THREE.Mesh;
      if (!mesh.isMesh) return;
      const slots = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const slot of slots) {
        for (const value of Object.values(slot)) {
          if (value instanceof THREE.Texture && !value.isRenderTargetTexture && value.image) textures.add(value);
        }
      }
    });
    // Keep input responsive without making each upload wait for a rendered frame.
    // Electron can throttle animation frames while the stage is covered or minimized.
    let sliceStart = performance.now();
    for (const texture of textures) {
      if (performance.now() - sliceStart >= 6) {
        await new Promise<void>(resolve => setTimeout(resolve, 0));
        sliceStart = performance.now();
      }
      ensureCurrent();
      this.renderer.initTexture(texture);
    }
    ensureCurrent();
    await this.renderer.compileAsync(root, this.camera, this.scene);
    ensureCurrent();
    // Compile the alternate light count without touching the visible scene.
    const alternate = new THREE.Scene();
    alternate.environment = this.scene.environment;
    alternate.add(this.keyLight.clone(), this.rimLight.clone(), this.ambient.clone());
    if (!this.startupFill.visible) {
      const fill = this.startupFill.clone();
      fill.visible = true;
      alternate.add(fill);
    }
    await this.renderer.compileAsync(root, this.camera, alternate);
    ensureCurrent();
  }

  private externalController: ExternalStageController | null = null;

  setExternalController(controller: ExternalStageController | null) {
    this.externalController = controller;
  }

  adoptExternalAvatar(avatar: Avatar, root: THREE.Object3D, info: ModelInfo): ModelInfo {
    this.unloadModel();
    this.avatar = avatar;
    this.modelRoot = root;
    this.modelKind = info.format;
    this.onModelReady?.(info);
    return info;
  }

  clearModel() {
    this.unloadModel();
  }

  setPartVisible(label: string, visible: boolean) {
    return this.magnoliaMaterials?.setPartVisible(label, visible) ?? false;
  }

  private setupMMD(mmd: THREE.SkinnedMesh, url: string): ModelInfo {
    // MMD 单位约 8cm，缩放到米制
    mmd.scale.setScalar(MMD_MODEL_SCALE);
    mmd.updateMatrixWorld(true);
    // three-stdlib 的 MMDLoader 没给颜色贴图标记 sRGB，
    // 新版 three 会把它们当线性数据导致颜色发灰，这里补上
    const mats = Array.isArray(mmd.material) ? mmd.material : [mmd.material];
    for (const m of mats as THREE.MeshToonMaterial[]) {
      if (m.map) m.map.colorSpace = THREE.SRGBColorSpace;
      const envMap = (m as any).envMap as THREE.Texture | null;
      if (envMap) envMap.colorSpace = THREE.SRGBColorSpace;
      m.needsUpdate = true;
    }
    this.magnoliaMaterials?.enable(this.quality.pbr !== false);
    // MMD 卡通材质自带环境色贡献，灯光基准略低于 PBR 模型
    // （此前压得更低是为掩盖贴图色彩空间 bug 的过曝假象，bug 已修复）
    this.lightBase = { key: 1.5, rim: 0.5, amb: 0.75 };
    this.applyLights();

    const av = makeMeshAvatar(mmd, MMD_BONES, MMD_MORPHS);
    this.avatar = av;
    // 动捕校准必须用 T-pose 世界坐标；摆臂之后再采集会把下垂写进参考方向
    this.emit('onTPose', mmd, null);

    // 先保留 T-pose 作为 Mixamo 重定向基准，再放低手臂。
    this.motion.attach(mmd);
    this.captureMotionIdle(mmd, av);
    this.motion.onPhysicsReset = () => {
      this.physicsResetPending = this.physics !== null;
    };
    this.physicsAfterFirstFrame = true;
    return this.finishSetup(mmd, url, 'pmx', true);
  }

  private detachPhysics() {
    this.physicsGen += 1;
    this.physics = null;
    this.phyAcc = 0;
    this.physicsBones = [];
    this.physicsResetPending = false;
  }

  /** 关掉并且释放 wasm 里的刚体。换模型、初始化失败时用；普通开关只 detach，留着下次复用。 */
  private dropPhysics() {
    const held = this.physicsHeld ?? this.physics;
    this.physicsGen += 1;
    this.physics = null;
    this.physicsHeld = null;
    this.phyAcc = 0;
    this.physicsBones = [];
    this.physicsResetPending = false;
    releaseMmdPhysics(held);
  }

  /** 物理库抛错后的兜底：缩放被留在 1、parent 被摘掉时，下一帧改回来。 */
  private keepMmdModelScale() {
    const mesh = this.modelRoot;
    if (this.modelKind !== 'pmx' || !mesh) return;
    const s = mesh.scale;
    if (Math.abs(s.x - MMD_MODEL_SCALE) > 0.02
        || Math.abs(s.y - MMD_MODEL_SCALE) > 0.02
        || Math.abs(s.z - MMD_MODEL_SCALE) > 0.02) {
      s.setScalar(MMD_MODEL_SCALE);
    }
    if (!mesh.parent && this.scene) mesh.parent = this.scene;
  }

  private stepMmdPhysics(dt: number) {
    const physics = this.physics;
    if (!physics) return;
    const bones = this.physicsBones;
    for (const { bone, animated } of bones) captureBone(bone, animated);
    try {
      physics.update(dt);
      for (const { bone, motion, animated } of bones) {
        motion.sample(bone, animated.quat, animated.pos, dt);
      }
    } catch (e) {
      console.warn('MMD 物理步进失败，已关闭：', e);
      this.dropPhysics();
    } finally {
      restorePhysicsPose(bones);
      physics.mesh.updateMatrixWorld(true);
    }
  }

  private initializePhysicsBones(physics: MMDPhysics) {
    const bones = new Map<THREE.Bone, boolean>();
    for (const { bone, params } of physics.bodies) {
      const { type, boneIndex } = params as PhysicsBodyParams;
      if (type === 0 || boneIndex === -1 || !bone) continue;
      bones.set(bone, type === 1 || bones.get(bone) === true);
    }
    this.physicsBones = Array.from(bones, ([bone, drivesPosition]) => {
      const snapshot = () => ({ pos: bone.position.clone(), quat: bone.quaternion.clone() });
      const small = isSmallPhysicsPart(bone.name);
      let smallAncestors = 0;
      if (small) {
        for (let parent = bone.parent; parent; parent = parent.parent) {
          if (isSmallPhysicsPart(parent.name)) smallAncestors++;
        }
      }
      return {
        bone, drivesPosition, animated: snapshot(),
        motion: new PhysicsMotion(small, bone.position.length(), smallAncestors),
      };
    });
  }

  private resetMmdPhysics(physics: MMDPhysics) {
    const mesh = physics.mesh;
    const ammo = (globalThis as unknown as {
      Ammo: { btVector3: new (x: number, y: number, z: number) => object };
    }).Ammo;
    const zero = new ammo.btVector3(0, 0, 0);
    try {
      inMmdModelSpace(mesh, () => physics.reset());
      for (const { params, body } of physics.bodies) {
        if ((params as PhysicsBodyParams).type === 0) continue;
        const rigidBody = body as {
          setLinearVelocity(value: object): void;
          setAngularVelocity(value: object): void;
          clearForces(): void;
          activate(force: boolean): void;
        };
        rigidBody.setLinearVelocity(zero);
        rigidBody.setAngularVelocity(zero);
        rigidBody.clearForces();
        rigidBody.activate(true);
      }
      for (const { motion } of this.physicsBones) {
        motion.reset();
      }
    } finally {
      ammoDestroy(zero);
    }
  }

  private async attachPhysics() {
    const gen = ++this.physicsGen;
    if (!this.quality.physics || this.physics) return;
    if (this.physicsHeld) {
      if (gen !== this.physicsGen || !this.quality.physics) return;
      this.physics = this.physicsHeld;
      this.initializePhysicsBones(this.physics);
      this.physicsResetPending = true;
      return;
    }
    const mmd = this.modelRoot as THREE.SkinnedMesh | null;
    if (this.modelKind !== 'pmx' || !mmd?.isSkinnedMesh) return;
    try {
      await this.ensureAmmo();
      if (gen !== this.physicsGen || !this.quality.physics) return;
      installMmdPhysicsFix();
      const ud = (mmd.geometry as THREE.BufferGeometry).userData.MMD;
      if (!ud?.rigidBodies?.length) return;
      const bodyParams = (ud.rigidBodies as MmdRigidBodyParams[]).map((body) => {
        if (body.type === 0) return body;
        const small = isSmallPhysicsPart(mmd.skeleton.bones[body.boneIndex]?.name ?? '');
        return {
          ...body,
          positionDamping: Math.max(body.positionDamping, small ? 0.74 : MIN_LINEAR_DAMPING),
          rotationDamping: Math.max(body.rotationDamping, small ? 0.97 : MIN_ANGULAR_DAMPING),
        };
      });
      let created: MMDPhysics | null = null;
      let bones: PhysicsBone[] = [];
      const restFrames = mmd.skeleton.getBoneByName('MX_Ribbon_0_1') ||
        ud.rigidBodies.some((body: {name:string}) => body.name === 'WH_contact_upperBack');
      try {
        created = inMmdModelSpace(mmd, () => {
          if (!restFrames) {
            return new MMDPhysics(mmd, bodyParams, ud.constraints);
          }
          // Build authored cuff and hair joint frames at bind pose, even mid-motion.
          const pose = mmd.skeleton.bones.map(b => [b.position.clone(), b.quaternion.clone()] as const);
          try {
            mmd.skeleton.pose();
            mmd.updateMatrixWorld(true);
            return new MMDPhysics(mmd, bodyParams, ud.constraints);
          } finally {
            mmd.skeleton.bones.forEach((b, i) => {
              b.position.copy(pose[i][0]);
              b.quaternion.copy(pose[i][1]);
            });
            mmd.updateMatrixWorld(true);
          }
        });
        this.initializePhysicsBones(created);
        bones = this.physicsBones;
        if (restFrames) this.resetMmdPhysics(created);
        created.warmup(60);
        this.physics = created;
        this.physicsHeld = created;
      } catch (e) {
        console.warn('MMD 物理初始化失败，继续以无物理模式运行：', e);
        releaseMmdPhysics(created);
        this.physicsBones = [];
      } finally {
        restorePhysicsPose(bones);
        mmd.updateMatrixWorld(true);
      }
    } catch (e) {
      console.warn('MMD 物理初始化失败，继续以无物理模式运行：', e);
      if (gen === this.physicsGen) this.physics = null;
    }
  }

  private ensureAmmo(): Promise<unknown> {
    if (this.ammoReady) return this.ammoReady;
    this.ammoReady = (async () => {
      const w = window as any;
      if (typeof w.Ammo !== 'function' && typeof w.Ammo !== 'object') {
        await new Promise<void>((resolve, reject) => {
          const s = document.createElement('script');
          const base = import.meta.env.BASE_URL.endsWith('/')
            ? import.meta.env.BASE_URL
            : `${import.meta.env.BASE_URL}/`;
          s.src = `${base}libs/ammo.wasm.js`;
          s.async = true;
          s.onload = () => resolve();
          s.onerror = () => reject(new Error('ammo.wasm.js 加载失败'));
          document.head.appendChild(s);
        });
      }
      if (typeof w.Ammo === 'function') {
        w.Ammo = await w.Ammo();
      }
      return w.Ammo;
    })().catch((e) => {
      this.ammoReady = null;
      throw e;
    });
    return this.ammoReady;
  }

  private captureMotionIdle(root: THREE.Object3D, avatar: Avatar) {
    this.idle.placeRest(avatar);
    if (avatar.isVRM) this.vrm?.humanoid.update();
    root.updateMatrixWorld(true);
    this.motion.captureInitialPose();
  }

  private finishSetup(root: THREE.Object3D, url: string, format: string,
                      supportsVmd: boolean): ModelInfo {
    this.scene.add(root);
    root.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh) return;
      const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      mesh.castShadow = materials.some((mat) => !mat.transparent || mat.opacity >= 0.95);
      // 脸部、睫毛和头发的自阴影会在低多边形曲面上形成三角形 shadow acne。
      // 人物仍向地面和舞台投影，但不接收自身或其他人物网格的阴影。
      mesh.receiveShadow = false;
    });
    this.modelRoot = root;
    this.modelKind = format;
    if (format !== 'pmx') {
      this.motion.attach(root, format, this.vrm);
      if (this.avatar) this.captureMotionIdle(root, this.avatar);
    }
    void this.motion.loadIdle('/assets/motions/idle-breathing.xkmotion');
    // 保持当前站位（换模型不强制回中心）
    root.position.x = this.stand.x;
    root.position.y = this.petMode ? this.stand.y : 0;
    if (this.petMode) root.position.z = 0;
    this.camRig.focusX = this.stand.x;
    if (format === 'pmx' && !this.petMode && (root as THREE.SkinnedMesh).isSkinnedMesh) {
      this.contact = new StageContact(root as THREE.SkinnedMesh);
      this.scene.add(this.contact.surface);
      this.gestureProps = new GestureProps(root as THREE.SkinnedMesh);
      this.gestureFace = new GestureFace(root as THREE.SkinnedMesh);
      this.scene.add(this.gestureProps.root);
    }
    if (this.avatar) this.emit('onAvatarReady', root, this.avatar, this.vrm);
    this.refreshCharacterLighting();

    // 根据模型头部实际高度设置镜头。桌宠保持自己的固定机位，避免被全身景别拉出画面。
    const head = this.avatar!.bone('head');
    if (head && !this.petMode) {
      this.camRig.headY = head.getWorldPosition(new THREE.Vector3()).y + 0.06;
    }
    if (this.petMode) {
      this.layoutPetDesk();
      if (!this.petPlaced) this.placePetInitially();
      else this.seatPet();
    } else {
      this.camRig.set('full', true);
    }

    const info: ModelInfo = {
      url, format,
      morphNames: this.avatar!.morphNames(),
      supportsVmd,
      supportsPbr: !!this.magnoliaMaterials,
      fittingParts: this.magnoliaMaterials?.fittingParts,
    };
    this.onModelReady?.(info);
    return info;
  }

  private unloadModel() {
    this.cancelPmxParse?.();
    this.physicsAfterFirstFrame = false;
    this.loadSeq++;
    this.characterLighting.clear();
    this.magnoliaMaterials?.dispose();
    this.magnoliaMaterials = null;
    this.danceRequest += 1;
    this.bgmGen += 1;
    this._danceLive = false;
    this.danceCamera = null;
    this.danceCameraOwned = false;
    this.bgm.stop();
    this.emit('onAvatarUnload');
    this.motion?.detach();
    this.camRig.stopVmd();
    this.stand.reset();
    this.camRig.resetFocus();
    this.automaticFrame = null;
    this.framingSample = null;
    this.walkLocActive = false;
    this.walkLocUrl = '';
    this.dropPhysics();
    this.modelKind = '';
    this.expr.reset();
    this.director.reset();
    this.lipsync.setTalking(false);
    this.contact?.dispose();
    this.contact = undefined;
    this.gestureProps?.dispose();
    this.gestureProps = undefined;
    this.gestureFace = undefined;
    if (this.modelRoot) {
      this.scene.remove(this.modelRoot);
      disposeGpu(this.modelRoot);
      this.modelRoot = null;
    }
    this.vrm = null;
    this.avatar = null;
  }

  // ---------- 对外控制 ----------
  playMotion(url: string, opts?: {
    once?: boolean;
    holdLast?: boolean;
    bgm?: string;
    camera?: string;
    onEnded?: () => void;
    signal?: AbortSignal;
    onOutcome?: (outcome: MotionOutcome) => void;
    /** 只有舞蹈才出配乐；其它动作即使传了 bgm 也不播。 */
    dance?: boolean;
    followBones?: boolean;
  }) {
    // 用户主动播别的动作时，取消「到位停走路」的所有权
    if (url !== this.walkLocUrl) this.walkLocActive = false;
    const isDance = !!opts?.dance;
    if (opts?.signal?.aborted || (!isDance && this._danceLive)) {
      return Promise.resolve(false);
    }
    this.emit('onMotionWillPlay');
    this.danceCamera = null;
    this.danceCameraOwned = false;
    const gen = ++this.bgmGen;
    this.bgm.onEnded = null;
    const finish = () => {
      if (gen !== this.bgmGen) return;
      this.bgm.onEnded = null;
      this.bgm.stop();
      this._danceLive = false;
      this.danceCamera = null;
      this.danceCameraOwned = false;
      if (opts?.camera && !this.reviewCameraActive) this.camRig.stopVmd();
      opts?.onEnded?.();
    };
    this.motion.onStopped = finish;
    this._danceLive = isDance;
    this.bgm.stop();
    const onStart = () => {
      if (gen !== this.bgmGen) return;
      if (opts?.camera && !this.reviewCameraActive) {
        this.automaticFrame = null;
        void this.camRig.playVmd(opts.camera);
      }
      if (isDance && opts?.bgm) {
        this.bgm.play(opts.bgm, { loop: false });
        if (this.bgm.ducked) this.bgm.setDuck(0.55, 180);
        this.bgm.onEnded = () => {
          if (gen === this.bgmGen) this.motion.stop();
        };
      }
    };
    const withMusic = isDance && !!opts?.bgm;
    return this.motion.play(url, {
      once: withMusic ? false : opts?.once, holdLast: withMusic ? false : opts?.holdLast, onStart,
      signal: opts?.signal, onOutcome: opts?.onOutcome,
      releaseAvatarAction: this.avatar?.actionActive ? this.avatar.stopAction : undefined,
    }).then((ok) => {
      if (!ok) finish();
      // Start while the rig blends into the first pose, not after a possibly
      // low or travelling opening pose has already left the previous shot.
      if (ok && gen === this.bgmGen && isDance && opts?.followBones && !opts.camera
          && this.automaticFrame && !this.automaticFrame.move && !this.camSizeLock?.length
          && !this.reviewCameraActive && !this.camRig.vmdPlaying && this.modelRoot && this.avatar
          && this.motion.framingClip) {
        this.danceCamera = createDanceCamera(this.modelRoot, this.avatar, this.camRig.headY,
          this.motion.framingClip, this.automaticFrame.size, this.camera);
        this.danceCameraOwned = !!this.danceCamera;
        if (this.danceCamera) this.camRig.releasePreset();
      }
      return ok;
    });
  }

  stopMotion(opts?: { keepCamera?: boolean }) {
    this.danceCamera = null;
    this.danceCameraOwned = false;
    this.danceRequest += 1;
    this.bgmGen += 1;
    this._danceLive = false;
    this.walkLocActive = false;
    this.bgm.stop();
    this.motion.stop();
    if (!opts?.keepCamera) this.camRig.stopVmd();
  }

  /** 非舞蹈拍一上场就停歌，不要等动作真正开播（中间可能空 1 秒多）。 */
  silenceBgm() {
    if (this._danceLive) return;
    this.bgmGen += 1;
    this.bgm.onEnded = null;
    this.bgm.stop();
  }

  setBgmVolume(v: number) {
    this.bgm.setVolume(v);
  }

  /** 舞已经定了、歌可能还在加载：先占住，别让走路/说话动作把即将开的歌掐掉。 */
  holdDance() {
    this._danceLive = true;
    return ++this.danceRequest;
  }

  setEmotion(e: EmotionKey, intensity = 0.85) {
    this.director.setMood(e, intensity);
    if (this.modelKind === 'live2d') this.externalController?.setEmotion?.(e, intensity);
  }

  triggerAction(a: ActionKey) {
    this.idle.trigger(a);
  }

  playAction(name: string): boolean {
    if (this.motion.active) return false;
    return this.avatar?.playAction?.(name) ?? false;
  }

  setMorph(name: string, on: boolean | number) {
    this.expr.setMorphTarget(name, on);
  }

  setPerformanceExpression(name: string, weight: number, seconds: number) {
    this.expr.setCue(name, weight, seconds);
  }

  releasePerformanceExpressions() {
    this.expr.releaseCues();
  }

  resetMorphs() {
    this.expr.resetMorphs();
  }

  setCamera(preset: CamPreset, instant = false) {
    if (this.petMode) return;
    this.camRig.set(preset, instant);
  }

  /**
   * 桌宠机位固定，人大约占屏幕高度的三成。
   * 她可以靠到四边：头顶不出画面，底下至少留半个身子，左右至少留半个身子。
   */
  layoutPetDesk() {
    if (!this.petMode || !this.camera || !this.host) return;
    const w = this.host.clientWidth || window.innerWidth;
    const h = this.host.clientHeight || window.innerHeight;
    if (w < 2 || h < 2) return;
    this.camera.fov = 26;
    this.camera.aspect = w / h;
    this.camera.near = 0.1;
    this.camera.far = 80;
    this.camera.up.set(0, 1, 0);
    this.camera.position.set(0, 1.55, 12.4);
    this.camera.lookAt(0, 1.85, 0);
    this.camera.updateProjectionMatrix();
    this.camera.updateMatrixWorld();
    this.controls.target.set(0, 1.85, 0);
    if (this.modelRoot && (this.petWatchAlong || !this.petFits(this.stand.x, this.stand.y, 'edge'))) {
      this.petPath = [];
      const p = this.petWatchAlong
        ? this.petEdge(this.stand, false)
        : this.clampPet(this.stand.x, this.stand.y);
      this.stand.placeXY(p.x, p.y);
    }
  }

  /** 换人之后重置站位，并忘掉上一只的位置 */
  private seatPet() {
    const p = this.petWatchAlong ? this.petEdge({ x: 0, y: 0 }, false) : this.clampPet(0, 0);
    this.stand.placeXY(p.x, p.y);
    if (this.modelRoot) {
      this.modelRoot.position.set(this.stand.x, this.stand.y, 0);
    }
    this.petSpot = null;
    this.lastSpotKey = '';
    window.companionDesktop?.setPetSpot?.(null);
  }

  private async preloadPetSpot() {
    try {
      const spot = await window.companionDesktop?.getPetSpot?.();
      if (spot && Number.isFinite(Number(spot.x)) && Number.isFinite(Number(spot.y))) {
        this.petSpot = { x: Number(spot.x), y: Number(spot.y) };
      }
    } catch { /* 壳还没准备好 */ }
    this.petSpotReady = true;
    this.placePetInitially();
  }

  private placePetInitially() {
    if (this.petPlaced || !this.petSpotReady || !this.modelRoot || !this.petMode) return;
    this.petPlaced = true;
    if (this.petSpot) this.applyPetSpot(this.petSpot);
    else this.seatPet();
  }

  private applyPetSpot(spot: { x: number; y: number }) {
    const ndcX = Math.max(-1, Math.min(1, spot.x));
    const ndcY = Math.max(-1, Math.min(1, spot.y));
    const raw = this.deskPoint(ndcX, ndcY);
    const p = this.petWatchAlong ? this.petEdge(raw, false) : this.clampPet(raw.x, raw.y);
    this.petPath = [];
    this.stand.placeXY(p.x, p.y);
    if (this.modelRoot) this.modelRoot.position.set(p.x, p.y, 0);
    this.lastSpotKey = `${Math.round(ndcX * 1000) / 1000},${Math.round(ndcY * 1000) / 1000}`;
  }

  private notePetSpot(dt: number) {
    if (!this.petMode || !this.petPlaced || this.petHeld || !this.modelRoot || !this.camera) return;
    this.petSpotClock += dt;
    if (this.petSpotClock < 1) return;
    this.petSpotClock = 0;
    const p = this.projectNdc(this.stand.x, this.stand.y, 0);
    if (p.z > 1) return;
    const x = Math.max(-1, Math.min(1, Math.round(p.x * 1000) / 1000));
    const y = Math.max(-1, Math.min(1, Math.round(p.y * 1000) / 1000));
    const key = `${x},${y}`;
    if (key === this.lastSpotKey) return;
    this.lastSpotKey = key;
    window.companionDesktop?.setPetSpot?.({ x, y });
  }

  /** 鼠标射线打在 z=0 平面上，返回脚的高度（胸口在射线点下方 0.9） */
  private deskPoint(ndcX: number, ndcY: number) {
    const cam = this.camera.position;
    this.petRay.set(ndcX, ndcY, 0.5).unproject(this.camera);
    const dz = this.petRay.z - cam.z;
    const t = Math.abs(dz) > 1e-4 ? (0 - cam.z) / dz : 0;
    const hitY = cam.y + (this.petRay.y - cam.y) * t;
    return {
      x: cam.x + (this.petRay.x - cam.x) * t,
      y: hitY - 0.9,
    };
  }

  private clientToDesk(clientX: number, clientY: number) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndcX = ((clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1;
    const ndcY = -((clientY - rect.top) / Math.max(1, rect.height)) * 2 + 1;
    const p = this.deskPoint(
      Math.max(-1, Math.min(1, ndcX)),
      Math.max(-1, Math.min(1, ndcY)),
    );
    return this.clampPet(p.x, p.y);
  }

  private projectNdc(x: number, y: number, z: number) {
    this.petRay.set(x, y, z).project(this.camera);
    return { x: this.petRay.x, y: this.petRay.y, z: this.petRay.z };
  }

  /** edge：可靠边。full：整个人都在画面里。 */
  private petFits(x: number, feetY: number, mode: 'edge' | 'full') {
    if (!this.camera) return true;
    const head = this.projectNdc(x, feetY + 1.7, 0);
    const mid = this.projectNdc(x, feetY + 0.85, 0);
    const feet = this.projectNdc(x, feetY, 0);
    const left = this.projectNdc(x - 0.32, feetY + 1.05, 0);
    const right = this.projectNdc(x + 0.32, feetY + 1.05, 0);
    if (head.z > 1 || feet.z > 1) return false;
    if (mode === 'edge') {
      if (head.y > 0.97) return false;
      if (mid.y < -1) return false;
      if (Math.abs(mid.x) > 1) return false;
      return true;
    }
    return head.y <= 0.93 && feet.y >= -0.93 && left.x >= -0.96 && right.x <= 0.96;
  }

  /** 从越界点往画面中心收，收到刚好满足规则的位置 */
  private pullPet(x: number, y: number, mode: 'edge' | 'full') {
    if (this.petFits(x, y, mode)) return { x, y };
    let lo = 0;
    let hi = 1;
    for (let i = 0; i < 16; i++) {
      const t = (lo + hi) / 2;
      const px = x + (0 - x) * t;
      const py = y + (0 - y) * t;
      if (this.petFits(px, py, mode)) hi = t;
      else lo = t;
    }
    return { x: x + (0 - x) * hi, y: y + (0 - y) * hi };
  }

  private clampPet(x: number, y: number) {
    return this.pullPet(x, y, 'edge');
  }

  /** 点她一下：如果身子出了画面，走回能看全的位置 */
  petReveal() {
    if (!this.petMode || !this.modelRoot) return;
    if (this.petFits(this.stand.x, this.stand.y, 'full')) return;
    const goal = this.pullPet(this.stand.x, this.stand.y, 'full');
    this.petPath = [];
    this.petHeld = false;
    this.stand.onArrive = () => this.finishWalkLocomotion();
    this.petNextWalk = performance.now() + 8000;
    if (!this.stand.goToXY(goal.x, goal.y, 0.9)) return;
    void this.startWalkLocomotion();
  }

  /** 脚边的屏幕坐标，桌宠塔罗按钮跟着人走 */
  petFeetPoint(): { x: number; y: number } | null {
    if (!this.petMode || !this.renderer || !this.camera) return null;
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.petRay.set(this.stand.x, this.stand.y + 0.02, 0).project(this.camera);
    if (this.petRay.z > 1) return null;
    return {
      x: rect.left + (this.petRay.x * 0.5 + 0.5) * rect.width,
      y: rect.top + (-this.petRay.y * 0.5 + 0.5) * rect.height,
    };
  }

  /** 头顶附近的屏幕坐标，给字幕跟着人走 */
  petBubblePoint(): { x: number; y: number } | null {
    if (!this.petMode || !this.renderer || !this.camera) return null;
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.petRay.set(this.stand.x, this.stand.y + 1.72, 0).project(this.camera);
    if (this.petRay.z > 1) return null;
    return {
      x: rect.left + (this.petRay.x * 0.5 + 0.5) * rect.width,
      y: rect.top + (-this.petRay.y * 0.5 + 0.5) * rect.height,
    };
  }

  setPetWatchAlong(on: boolean) {
    const next = !!on;
    if (this.petWatchAlong === next) return;
    this.petWatchAlong = next;
    this.petEdgeSide = null;
    if (!next || !this.petMode || !this.modelRoot || this.petHeld) return;
    this.petPath = [this.petEdge(this.stand, false)];
    this.petNextWalk = performance.now() + 7000;
    this.stepPetPath();
  }

  canPetWander() {
    return this.petMode && !!this.modelRoot && !this.petHeld
      && !this.stand.isMoving && !this._danceLive
      && performance.now() >= this.petNextWalk;
  }

  petWanderOnce() {
    if (!this.canPetWander()) return;
    const here = { x: this.stand.x, y: this.stand.y };
    if (Math.random() < 0.22) {
      this.petNextWalk = performance.now() + 4000 + Math.random() * 5000;
      return;
    }
    const dest = this.petWatchAlong
      ? this.petEdge(here)
      : (Math.random() < 0.72 ? this.petNearby(here) : this.petInterior());
    this.petPath = this.petWatchAlong ? [dest] : [this.petBend(here, dest), dest];
    this.petNextWalk = performance.now() + 7000;
    this.stepPetPath();
  }

  private petEdge(here: { x: number; y: number }, roam = true) {
    const current = this.projectNdc(here.x, here.y, 0);
    if (!this.petEdgeSide) {
      if (Math.abs(current.x) >= Math.abs(current.y)) this.petEdgeSide = current.x < 0 ? 'left' : 'right';
      else this.petEdgeSide = current.y < 0 ? 'bottom' : 'top';
    }
    const side = this.petEdgeSide;
    const vertical = side === 'left' || side === 'right';
    const edge = 0.82 + Math.random() * 0.12;
    const along = roam ? Math.random() * 1.44 - 0.72 : 0;
    const ndcX = vertical
      ? (side === 'left' ? -edge : edge)
      : Math.max(-0.78, Math.min(0.78, roam ? along : current.x));
    const ndcY = vertical
      ? Math.max(-0.78, Math.min(0.78, roam ? along : current.y))
      : (side === 'top' ? edge : -edge);
    const p = this.deskPoint(ndcX, ndcY);
    return this.clampPet(p.x, p.y);
  }

  private petInterior() {
    const ndcX = (Math.random() * 2 - 1) * (Math.random() < 0.4 ? 1 : 0.62);
    const ndcY = (Math.random() * 2 - 1) * (Math.random() < 0.4 ? 0.98 : 0.62);
    const p = this.deskPoint(ndcX, ndcY);
    return this.clampPet(p.x, p.y);
  }

  private petNearby(here: { x: number; y: number }) {
    const ang = Math.random() * Math.PI * 2;
    const dist = 0.35 + Math.random() * 0.85;
    return this.clampPet(here.x + Math.cos(ang) * dist, here.y + Math.sin(ang) * dist * 0.7);
  }

  private petBend(a: { x: number; y: number }, b: { x: number; y: number }) {
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    const mag = (Math.random() - 0.5) * Math.min(0.9, len * 0.5);
    return this.clampPet((a.x + b.x) / 2 + (-dy / len) * mag, (a.y + b.y) / 2 + (dx / len) * mag);
  }

  private stepPetPath() {
    const p = this.petPath.shift();
    if (!p) return;
    const speed = 0.48 + Math.random() * 0.32;
    this.stand.onArrive = () => {
      if (this.petPath.length && !this.petHeld) this.stepPetPath();
      else this.finishWalkLocomotion();
    };
    if (!this.stand.goToXY(p.x, p.y, speed)) {
      const cb = this.stand.onArrive;
      this.stand.onArrive = null;
      cb?.();
      return;
    }
    void this.startWalkLocomotion();
  }

  petGrab(clientX: number, clientY: number) {
    if (!this.petMode) return;
    this.petHeld = true;
    this.petPath = [];
    const p = this.clientToDesk(clientX, clientY);
    this.petGrabOffset = this.stand.x - p.x;
    this.petGrabOffsetY = this.stand.y - p.y;
    this.stand.placeXY(this.stand.x, this.stand.y);
    this.petNextWalk = performance.now() + 7000;
  }

  petSlide(clientX: number, clientY: number) {
    if (!this.petMode || !this.petHeld) return;
    const p = this.clientToDesk(clientX, clientY);
    const next = this.clampPet(p.x + this.petGrabOffset, p.y + this.petGrabOffsetY);
    this.stand.placeXY(next.x, next.y);
  }

  petRelease() {
    this.petHeld = false;
    this.petNextWalk = performance.now() + 4500 + Math.random() * 4000;
    this.notePetSpot(1);
  }

  /** 走到站台直径 1/4（左）/ 1/2（中）/ 3/4（右），并用走路动作走过去 */
  goToStand(slot: StandSlot) {
    if (this.camRig.vmdPlaying) return;
    if (this.modelKind === 'live2d' && this.externalController) {
      this.externalController.goToStand(slot);
      return;
    }
    if (!this.stand.goTo(slot)) return;
    void this.startWalkLocomotion();
  }

  /** 向左或向右挪一档 */
  stepStand(dir: 'left' | 'right') {
    if (!this.stand.step(dir === 'left' ? -1 : 1)) return;
    void this.startWalkLocomotion();
  }

  get standSlot(): StandSlot {
    return this.stand.slot;
  }

  placeReviewStand(slot: StandSlot) {
    if (this.petMode || this.modelKind === 'live2d') return;
    this.stand.slot = slot;
    this.stand.placeX(this.stand.slotX(slot));
    this.stand.update(0, this.modelRoot);
  }

  /** 从动作库挑走路循环，到位后停掉 */
  private async startWalkLocomotion() {
    if (this._danceLive) return;
    if (!this.petMode) this.stand.onArrive = () => this.finishWalkLocomotion();
    try {
      const { useAssetsStore } = await import('../stores/assets');
      const { api } = await import('../api/client');
      const assets = useAssetsStore();
      const candidates = assets.motions.filter((m) => !isMotionRejected(m));
      const walk =
        candidates.find((m) => /^walk\.vmd$/i.test(m.name)) ??
        candidates.find((m) =>
          /走路|walk/i.test(`${m.label}${m.name}`) && !/挥手|wave|cute/i.test(`${m.label}${m.name}`));
      if (!walk || !this.modelRoot) return;
      const url = api.assetUrl(walk);
      // 已经在走同款步态：只续上到位回调，不重播打断
      if (this.walkLocActive && this.motion.currentUrl === url) {
        this.walkLocUrl = url;
        return;
      }
      this.walkLocUrl = url;
      this.walkLocActive = true;
      await this.playMotion(url);
      if (!this.walkLocActive) return;
      if (!this.stand.isMoving && this.motion.currentUrl === url) {
        this.finishWalkLocomotion();
      }
    } catch (e) {
      console.warn('站位走路动作启动失败：', e);
    }
  }

  private finishWalkLocomotion() {
    if (!this.walkLocActive) return;
    this.walkLocActive = false;
    // 到位时走路资源可能还在加载或过渡，尚未成为 currentUrl。
    if (!this._danceLive) {
      this.bgmGen += 1;
      this.bgm.stop();
      this.motion.stop();
    }
    this.walkLocUrl = '';
  }

  playShot(id: CamShotId, instant = false, duration?: number) {
    if (this.petMode) return;
    if (this.modelKind === 'live2d' && this.externalController) {
      this.externalController.playShot(id);
      return;
    }
    if (this.reviewCameraActive) return;
    this.danceCamera = null;
    this.automaticFrame = null;
    this.camRig.playShot(this.clampCamSize(safeAutomaticShot(id)), instant, duration);
  }

  setReviewCameraActive(active: boolean) {
    this.reviewCameraActive = active;
    if (active) this.danceCamera = null;
    this.automaticFrame = null;
    if (!active) {
      this.setReviewPosePaused(false);
      this.setReviewSafeArea(false);
    }
  }

  setReviewSafeArea(visible: boolean) {
    this.host?.classList.toggle('review-safe-area', visible);
  }

  framingLimbPoints() {
    const root = this.modelRoot;
    if (!root) return [];
    if (this.framingBones?.root !== root) {
      const limbs: THREE.Object3D[] = [];
      const name = /^(?:左|右)(?:手首|足首)(?:[._-].*)?$|(?:left|right)[_. -]?(?:hand|foot)$/i;
      root.traverse(object => { if (name.test(object.name)) limbs.push(object); });
      this.framingBones = { root, limbs };
    }
    return this.framingBones.limbs.map(bone => bone.getWorldPosition(new THREE.Vector3()));
  }

  get bodyFramingSpeed() {
    return this.framingSpeed;
  }

  private framingPoints(size: CamShotId) {
    const av = this.avatar;
    if (!av || !this.modelRoot) return [];
    this.modelRoot.updateMatrixWorld(true);
    const points: THREE.Vector3[] = [];
    const head = av.bone('head');
    if (head) {
      const p = head.getWorldPosition(new THREE.Vector3());
      points.push(p, p.clone().add(new THREE.Vector3(0, 0.12, 0)));
    }
    if (size === 'close') return points;
    for (const key of ['leftUpperArm', 'rightUpperArm'] as const) {
      const bone = av.bone(key);
      if (bone) points.push(bone.getWorldPosition(new THREE.Vector3()));
    }
    if (size === 'full' || size === 'long') {
      points.push(...this.framingLimbPoints());
      points.push(new THREE.Vector3(this.stand.x, 0, 0));
    }
    return points;
  }

  setReviewPosePaused(paused: boolean, simulatePhysics = false) {
    this.reviewPhysics = paused && simulatePhysics;
    this.reviewPosePaused = paused;
    if (!paused && this.camRig) this.camRig.vmdFrozen = false;
  }

  seekReviewCamera(seconds: number) {
    this.camRig?.seekVmd(seconds);
  }

  playReviewShot(size: CamShotId, move?: CamShotId, instant = false) {
    if (this.petMode || !this.camRig) return;
    if (this.modelKind === 'live2d' && this.externalController) {
      this.externalController.playShot(size);
      return;
    }
    this.camRig.focusX = this.stand.x;
    const framedSize = this.clampCamSize(size);
    this.camRig.playFramedShot(framedSize, acceptsShot(framedSize, move) ? move : undefined, instant, undefined, { points: this.framingPoints(framedSize), fallback: false });
  }

  get reviewOwnsCamera() {
    return this.reviewCameraActive;
  }

  /** Orbit a detail at a fixed height, keeping wheel zoom and drag centered on it. */
  setReviewOrbit(height: number, distance: number, azimuth: number, elevation = 0, targetZ = 0) {
    if (!this.reviewCameraActive || !this.controls) return;
    this.controls.target.set(this.stand.x, height, targetZ);
    const horizontal = Math.cos(elevation)*distance;
    this.camera.position.set(this.stand.x + Math.sin(azimuth)*horizontal,
      height + Math.sin(elevation)*distance, targetZ + Math.cos(azimuth)*horizontal);
    this.controls.update();
  }

  get automaticShotSize() {
    return this.automaticFrame?.size;
  }

  playAutomaticFraming(size: CamShotId, move?: CamShotId, idleMove?: IdleMoveKind, onChange?: (move?: CamShotId, size?: CamShotId) => void, recovery = false, sameMotion = false) {
    if (this.petMode || !this.camRig || this.reviewCameraActive) return;
    const now = Date.now();
    if (sameMotion && (!this.motion.reframePlayback || this.stand.isMoving)) return;
    const interval = sameMotion ? 1400 : 4000;
    if (!recovery && this.automaticFrame
      && (now - this.lastAutomaticCutAt < interval || (!sameMotion && !this.danceLive && this.director.state === 'speaking'))) return;
    if (this.modelKind === 'live2d' && this.externalController) {
      this.externalController.playShot(size);
      return { size, move: undefined };
    }
    const framedSize = this.clampCamSize(size);
    this.camRig.focusX = this.stand.x;
    const points = this.framingPoints(framedSize);
    const previous = this.framingSample;
    const fit = previous && previous.root === this.modelRoot
      && this.clock.elapsedTime - previous.time <= 0.25
      ? predictFraming(points, previous.points.slice(0, points.length), this.clock.elapsedTime - previous.time)
      : points;
    const actual = this.camRig.playFramedShot(framedSize, acceptsShot(framedSize, move) ? move : undefined,
      false, this.camera.fov, { points: fit, fallback: !!move }, idleMove);
    this.automaticFrame = { size: framedSize, move: actual, onChange, recovered: false };
    this.framingClipped = 0;
    if (!recovery) this.lastAutomaticCutAt = now;
    return { size: framedSize, move: actual };
  }

  private monitorAutomaticFraming(dt: number) {
    const follow = this.danceCamera;
    if (follow && this.automaticFrame && this._danceLive) {
      if (this.reviewCameraActive || this.camSizeLock?.length || this.headAuditActive || this.camRig.driving) return;
      follow.update(this.motion.previewTime.time, dt);
      this.camera.position.copy(follow.position);
      this.controls.target.copy(follow.target);
      this.camera.lookAt(this.controls.target);
      if (this.automaticFrame.size !== follow.size) {
        this.automaticFrame.size = follow.size;
        this.automaticFrame.onChange?.(undefined, follow.size);
      }
      return;
    }
    this.framingElapsed += dt;
    if (this.framingElapsed < 0.1 || !this.modelRoot || this.petMode || this.reviewCameraActive || this.headAuditActive) return;
    const elapsed = this.framingElapsed;
    this.framingElapsed = 0;
    const frame = this.automaticFrame;
    const size: CamShotId = 'full';
    const points = this.framingPoints(size);
    const time = this.clock.elapsedTime;
    const before = this.framingSample;
    this.framingSample = { root: this.modelRoot, time, points, size };
    const gap = time - (before?.time ?? time);
    this.framingSpeed = before?.root === this.modelRoot && before.size === size && gap > 0 && gap < 0.3
      && before.points.length === points.length
      ? points.reduce((peak, point, i) => Math.max(peak, point.distanceTo(before.points[i]) / gap), 0)
      : 0;
    if (!frame || this.camRig.driving || !points.length) return;
    const usedPoints = frame.size === 'full' || frame.size === 'long' ? points : this.framingPoints(frame.size);
    this.camera.updateMatrixWorld(true);
    if (!outsideSafeFrame(this.camera, usedPoints)) {
      frame.recovered = false;
      this.framingClipped = 0;
      return;
    }
    this.framingClipped += elapsed;
    if (frame.recovered || this.framingClipped < 0.3) return;
    this.playAutomaticFraming(frame.size, undefined, undefined, frame.onChange, true);
    if (this.automaticFrame) this.automaticFrame.recovered = true;
    if (frame.move) frame.onChange?.();
  }

  playIdleCut(size: CamShotId, move: IdleMoveKind, duration?: number) {
    this.automaticFrame = null;
    if (this.petMode || this.reviewCameraActive) return;
    if (this.modelKind === 'live2d' && this.externalController) {
      this.externalController.playShot(size);
      return;
    }
    this.camRig.playIdleCut(this.clampCamSize(size), move, duration);
  }

  playCameraVmd(url: string, opts?: { once?: boolean; review?: boolean; adapt?: boolean }) {
    if (this.petMode || this.camSizeLock?.length || (this.reviewCameraActive && !opts?.review)) return Promise.resolve();
    this.danceCamera = null;
    this.automaticFrame = null;
    this.stand.placeXY(this.stand.x, this.stand.y);
    return this.camRig.playVmd(url, opts);
  }

  preloadReviewCamera(url: string, adapt: boolean) {
    return this.camRig?.preloadVmd(url, adapt);
  }

  /** 景别锁：特写/半身近的落到 3/4，远景落到全身；运镜（偏转/俯仰）原样放行 */
  clampCamSize(id: CamShotId): CamShotId {
    if (this.petMode) return id === 'threeQ' ? 'threeQ' : 'full';
    const lock = this.camSizeLock;
    if (!lock?.length) return id;
    if (lock.includes(id)) return id;
    const sizes: CamShotId[] = ['close', 'bust', 'half', 'threeQ', 'full', 'long'];
    if (!sizes.includes(id)) return id;
    if (id === 'long') return lock.includes('full') ? 'full' : lock[lock.length - 1];
    return lock.includes('threeQ') ? 'threeQ' : lock[0];
  }

  stopCamera() {
    this.danceCamera = null;
    this.automaticFrame = null;
    this.camRig.stopVmd();
    this.camRig.playShot('full');
  }

  get cameraDriving() {
    return this.camRig.driving;
  }

  get threeCamera() {
    return this.camera;
  }

  get cameraHeadY() {
    return this.camRig.headY;
  }

  async sampleMotionHead(
    url: string,
    standX: number,
    onSample: (points: THREE.Vector3[], dt: number, time: number, duration: number) => void,
  ): Promise<boolean> {
    if (!this.modelRoot || this.headAuditActive) return false;
    const root = this.modelRoot;
    const oldX = this.stand.x;
    const oldPosition = root.position.clone();
    const oldRotation = root.rotation.clone();
    this.headAuditActive = true;
    try {
      this.stand.x = standX;
      root.position.x = standX;
      return await this.motion.sampleHead(url, onSample);
    } finally {
      this.stand.x = oldX;
      root.position.copy(oldPosition);
      root.rotation.copy(oldRotation);
      root.updateMatrixWorld(true);
      this.headAuditActive = false;
    }
  }

  get threeScene() {
    return this.scene;
  }

  get canvas() {
    return this.renderer?.domElement ?? null;
  }

  /**
   * 头到脚的一条屏幕胶囊。网格射线会在头发缝和裙子空档里漏点，
   * 桌宠改成按身体范围判断，点和拖都落在看得见的人身上。
   */
  petHitBody(): { ax: number; ay: number; bx: number; by: number; r: number } | null {
    if (!this.petMode) return null;
    return this.bodyCapsule();
  }

  /** 头到脚的屏幕胶囊。桌宠用来决定点击穿透，舞台射线漏点时也用它接一下。 */
  private bodyCapsule(): { ax: number; ay: number; bx: number; by: number; r: number } | null {
    if (!this.modelRoot || !this.renderer || !this.camera) return null;
    const rect = this.renderer.domElement.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return null;
    const headBone = this.avatar?.bone('head');
    let head: { x: number; y: number };
    if (headBone) {
      headBone.getWorldPosition(this.petTmp);
      this.petTmp.y += 0.16;
      head = this.clientOfWorld(this.petTmp.x, this.petTmp.y, this.petTmp.z, rect);
    } else {
      head = this.clientOfWorld(this.stand.x, this.stand.y + 1.7, 0, rect);
    }
    const foot = this.clientOfWorld(this.stand.x, this.stand.y + 0.02, 0, rect);
    const body = Math.hypot(head.x - foot.x, head.y - foot.y);
    if (body < 8) return null;
    let r = Math.max(28, body * 0.26);
    const cap = Math.max(r, body * 0.48);
    for (const key of ['leftUpperArm', 'rightUpperArm'] as const) {
      const bone = this.avatar?.bone(key);
      if (!bone) continue;
      bone.getWorldPosition(this.petTmp);
      const p = this.clientOfWorld(this.petTmp.x, this.petTmp.y, this.petTmp.z, rect);
      r = Math.max(r, distToSeg(p.x, p.y, head.x, head.y, foot.x, foot.y) + 16);
    }
    return { ax: head.x, ay: head.y, bx: foot.x, by: foot.y, r: Math.min(r, cap) };
  }

  private clientOfWorld(x: number, y: number, z: number, rect: DOMRect) {
    this.petRay.set(x, y, z).project(this.camera);
    return {
      x: rect.left + (this.petRay.x * 0.5 + 0.5) * rect.width,
      y: rect.top + (-this.petRay.y * 0.5 + 0.5) * rect.height,
    };
  }

  /** 屏幕坐标是否落在人物身上 */
  hitsAvatar(clientX: number, clientY: number) {
    const hit = this.bodyCapsule();
    if (!hit) return false;
    return distToSeg(clientX, clientY, hit.ax, hit.ay, hit.bx, hit.by) <= hit.r;
  }

  /**
   * 这一下点在哪。先打到网格上，头发缝漏了再按骨骼在屏幕上的位置分。
   * 舞台上没点到人就没有反应；桌宠胶囊里总会给出一块。
   */
  probeTouch(clientX: number, clientY: number): TouchZone | null {
    if (!this.modelRoot || !this.camera || !this.renderer || !this.avatar) return null;
    const rect = this.renderer.domElement.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return null;
    this.pointerNdc.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    this.pointerNdc.y = -((clientY - rect.top) / rect.height) * 2 + 1;
    this.raycaster.setFromCamera(this.pointerNdc, this.camera);
    const hits = this.raycaster.intersectObject(this.modelRoot, true);
    if (hits.length) {
      const zone = this.zoneOfPoint(hits[0].point);
      if (zone) return zone;
    }
    const cap = this.bodyCapsule();
    if (cap && distToSeg(clientX, clientY, cap.ax, cap.ay, cap.bx, cap.by) <= cap.r) {
      return this.zoneOnScreen(clientX, clientY, rect);
    }
    return null;
  }

  private boneAt(key: BoneKey, out: THREE.Vector3) {
    const bone = this.avatar?.bone(key);
    if (!bone) return null;
    return bone.getWorldPosition(out);
  }

  private zoneOfPoint(point: THREE.Vector3): TouchZone | null {
    const head = this.boneAt('head', new THREE.Vector3());
    if (!head) return null;
    const chest = this.boneAt('chest', new THREE.Vector3());
    const spine = this.boneAt('spine', new THREE.Vector3());
    const hips = this.boneAt('hips', new THREE.Vector3());
    const la = this.boneAt('leftUpperArm', new THREE.Vector3());
    const ra = this.boneAt('rightUpperArm', new THREE.Vector3());
    const dist = (p: THREE.Vector3 | null) => (p ? point.distanceTo(p) : 99);
    const armD = Math.min(dist(la), dist(ra));
    const torsoD = Math.min(dist(chest), dist(spine), dist(hips), dist(head));
    if (armD < 0.22 && armD + 0.05 < torsoD) return 'hand';
    if (dist(head) <= dist(chest) && dist(head) < 0.3) {
      return point.y > head.y + 0.05 ? 'head' : 'face';
    }
    if (chest && dist(chest) <= dist(spine) && dist(chest) <= dist(hips)) return 'chest';
    return 'waist';
  }

  private zoneOnScreen(clientX: number, clientY: number, rect: DOMRect): TouchZone {
    const spot = (key: BoneKey) => {
      const bone = this.avatar?.bone(key);
      if (!bone) return null;
      bone.getWorldPosition(this.petTmp);
      return this.clientOfWorld(this.petTmp.x, this.petTmp.y, this.petTmp.z, rect);
    };
    const head = spot('head');
    const chest = spot('chest');
    const hips = spot('hips') ?? spot('spine');
    const la = spot('leftUpperArm');
    const ra = spot('rightUpperArm');
    const marks: { zone: TouchZone; x: number; y: number }[] = [];
    if (head && chest) {
      marks.push({
        zone: 'head',
        x: head.x + (head.x - chest.x) * 0.35,
        y: head.y + (head.y - chest.y) * 0.35,
      });
      marks.push({
        zone: 'face',
        x: head.x + (chest.x - head.x) * 0.28,
        y: head.y + (chest.y - head.y) * 0.28,
      });
    } else if (head) {
      marks.push({ zone: 'head', x: head.x, y: head.y - 18 });
      marks.push({ zone: 'face', x: head.x, y: head.y + 16 });
    }
    if (chest) marks.push({ zone: 'chest', x: chest.x, y: chest.y });
    if (hips) marks.push({ zone: 'waist', x: hips.x, y: hips.y });
    if (la) marks.push({ zone: 'hand', x: la.x, y: la.y });
    if (ra) marks.push({ zone: 'hand', x: ra.x, y: ra.y });
    if (!marks.length) return 'waist';
    let best = marks[0];
    let bestD = Infinity;
    for (const m of marks) {
      const d = Math.hypot(clientX - m.x, clientY - m.y);
      if (d < bestD) {
        best = m;
        bestD = d;
      }
    }
    if (best.zone === 'hand' && chest) {
      const torso = Math.hypot(clientX - chest.x, clientY - chest.y);
      if (torso < bestD * 1.15) return 'chest';
    }
    return best.zone;
  }

  get avatarRoot() {
    return this.modelRoot;
  }

  get currentAvatar() {
    return this.avatar;
  }

  get motionActive() {
    return this.motion.active;
  }

  get currentMotionUrl() {
    return this.motion.currentUrl;
  }

  dispose() {
    this.disposed = true;
    this.releaseGl();
    for (const tex of this.platformTexCache.values()) tex.dispose();
    this.platformTexCache.clear();
  }

  /** 停掉渲染循环并丢掉 WebGL 上下文。透明全屏窗口不丢掉的话，GPU 进程会一直留着旧画布。 */
  private releaseGl() {
    this.loopGen += 1;
    // Invalidate pending texture loads and force the new scene to reload its backdrop.
    this.bgSeq += 1;
    this.bgUrl = '';
    this.bgFailed = false;
    this.resizeObserver?.disconnect();
    if (this.onVis) document.removeEventListener('visibilitychange', this.onVis);
    this.resizeObserver = null;
    this.onVis = null;
    if (this.scene) {
      try { this.unloadModel(); } catch { /* 模型可能已经卸过 */ }
      try { this.dropBackgroundTex(); } catch { /* */ }
      try { this.disposePlatform(); } catch { /* */ }
    }
    try { this.controls?.dispose(); } catch { /* */ }
    try { this.fxaaPass?.dispose(); } catch { /* */ }
    try { this.outputPass?.dispose(); } catch { /* */ }
    try { this.composer?.dispose(); } catch { /* */ }
    this.composer = null;
    this.fxaaPass = null;
    this.outputPass = null;
    try { this.environmentTarget?.dispose(); } catch { /* */ }
    this.environmentTarget = null;
    const gl = this.renderer;
    if (!gl) return;
    try { gl.forceContextLoss(); } catch { /* */ }
    try { gl.dispose(); } catch { /* */ }
    loseCanvas(gl.domElement);
    this.renderer = null as unknown as THREE.WebGLRenderer;
  }

  // ---------- 主循环 ----------
  private animate = (now = performance.now()) => {
    if (this.disposed || !this.pageVisible || this.presentationPaused) return;
    const gen = this.loopGen;
    requestAnimationFrame((timestamp) => {
      if (gen !== this.loopGen || this.disposed) return;
      this.animate(timestamp);
    });
    const interval = 1000 / 60;
    if (now + 0.8 < this.nextFrameAt) return;
    this.nextFrameAt = now - this.nextFrameAt >= interval ? now + interval : this.nextFrameAt + interval;
    const dt = Math.min(this.clock.getDelta(), 0.05);
    const t = this.clock.elapsedTime;
    if (this.petMode) {
      this.controls.enabled = false;
      this.notePetSpot(dt);
    }

    if (!this.headAuditActive) this.stand.update(dt, this.modelRoot);
    if (!this.petMode && !this.headAuditActive) {
      this.camRig.focusX = this.stand.x;
      this.camRig.update(dt);
      if (!this.camRig.driving) {
        const fov = 32 - this.director.camPush * 0.6;
        if (!this.reviewCameraActive && Math.abs(this.camera.fov - fov) > 0.002) {
          this.camera.fov = fov;
          this.camera.updateProjectionMatrix();
        }
        this.controls.update();
      }
    }
    for (const s of this.platformSpin) s.obj.rotation.y += s.speed * dt;

    if (this.avatar && !this.headAuditActive && !this.reviewPosePaused) {
      const av = this.avatar;
      av.beginFrame();

      this.expr.mouthValue = this.lipsync.value(t, dt);

      if (!this.applyPluginPose()) {
        const actionActive = this.motion.active || !!av.actionActive;
        this.expr.update(av, dt);
        if (actionActive) this.idle.pause();
        else {
          this.idle.update(av, dt, t);
          this.motion.updateIdle(dt);
        }
        this.motion.update(dt);
        // 表演导演：在闲置姿态之上叠加视线/微表演层（VMD 播放时自动让位）
        this.director.update(av, dt, actionActive);
      }

      av.update(dt);

      this.advanceMmdPhysics(dt);
      this.keepMmdModelScale();

      this.motion.pinHold();
    } else if (this.reviewPhysics && !this.headAuditActive) {
      this.advanceMmdPhysics(dt);
    }

    this.monitorAutomaticFraming(dt);
    this.magnoliaMaterials?.tail?.advance(dt);
    this.magnoliaMaterials?.cowlick?.advance(dt);
    this.emit('onFrame', dt);

    if (this.renderer) {
      this.renderAnimatedFrame();
      if (this.physicsAfterFirstFrame) {
        this.physicsAfterFirstFrame = false;
        const model = this.loadSeq;
        requestAnimationFrame(() => {
          if (this.disposed || this.loadSeq !== model) return;
          void this.attachPhysics();
        });
      }
    }
  };

  get reviewCameraMoving() {
    return !!this.camRig?.driving && !this.camRig.vmdFrozen;
  }

  private advanceMmdPhysics(dt: number) {
    // 固定步长补帧并保留余量；补步上限防止低性能设备陷入追帧。
    if (this.physics) {
      if (this.physicsResetPending) {
        this.physicsResetPending = false;
        this.phyAcc = 0;
        try {
          this.resetMmdPhysics(this.physics);
        } catch (e) {
          console.warn('MMD 物理重置失败，已关闭：', e);
          this.dropPhysics();
        }
      }
      this.phyAcc += dt;
      let steps = 0;
      while (this.physics && this.phyAcc >= PHY_STEP && steps < MAX_PHY_STEPS) {
        this.phyAcc -= PHY_STEP;
        this.stepMmdPhysics(PHY_STEP);
        steps += 1;
      }
      if (steps === MAX_PHY_STEPS && this.phyAcc >= PHY_STEP) this.phyAcc %= PHY_STEP;
    }
  }

  private renderAnimatedFrame() {
    if (!this.physicsBones.length || this.motion.holding || this.headAuditActive || this.physicsResetPending) {
      this.renderScene();
      return;
    }
    // 插值只用于画面，避免把显示姿态反馈给下一次动画或物理步进。
    const alpha = this.phyAcc / PHY_STEP;
    const bones = this.physicsBones;
    for (const { bone, drivesPosition, motion, animated } of bones) {
      captureBone(bone, animated);
      if (drivesPosition) {
        bone.position.add(this.physicsRenderOffset.lerpVectors(motion.previousOffset, motion.offset, alpha));
      }
      bone.quaternion.multiply(this.physicsRenderRotation.slerpQuaternions(motion.previousRotation, motion.rotation, alpha));
    }
    try {
      this.renderScene();
    } finally {
      restorePhysicsPose(bones);
      this.modelRoot?.updateMatrixWorld(true);
    }
  }

  private renderScene() {
    const seconds = this.motion.currentUrl ? this.motion.previewTime.time : 0;
    this.contact?.update(this.keyLight, this.platform?.visible ? this.stand.radius : 4.5,
      this.platform?.visible ? this.platformOpts.opacity : this.ground.visible ? 1 : 0);
    const tail = this.magnoliaMaterials?.tail;
    const cowlick = this.magnoliaMaterials?.cowlick;
    tail?.apply();
    cowlick?.apply();
    let restoreContact: void | (()=>void)=undefined;
    try {
      this.gestureProps?.update(this.motion.currentUrl, seconds);
      if (this.gestureProps?.motion && this.expr.allowsGestureFace) {
        this.gestureFace?.apply(this.gestureProps.motion, seconds * 30);
      }
      restoreContact=this.magnoliaMaterials?.garmentContact?.update(this.renderer);
      if (this.composer) this.composer.render();
      else {
        this.renderer.render(this.scene, this.camera);
        this.characterLighting.renderOutline(this.renderer, this.scene, this.camera);
      }
    } finally {
      this.gestureProps?.restore();
      if(typeof restoreContact === "function")restoreContact();
      this.gestureFace?.restore();
      cowlick?.restore();
      tail?.restore();
    }
  }

  /** 当场再渲一帧后导出 JPEG，不改主循环的 preserveDrawingBuffer。 */
  async captureStill(maxW = 1280): Promise<Blob> {
    if (!this.renderer) throw new Error('舞台未初始化');
    this.renderAnimatedFrame();
    const src = this.renderer.domElement;
    const scale = Math.min(1, maxW / Math.max(src.width, 1));
    const w = Math.max(1, Math.round(src.width * scale));
    const h = Math.max(1, Math.round(src.height * scale));
    const out = document.createElement('canvas');
    out.width = w;
    out.height = h;
    const ctx = out.getContext('2d');
    if (!ctx) throw new Error('无法截图');
    ctx.drawImage(src, 0, 0, w, h);
    return new Promise((resolve, reject) => {
      out.toBlob((b) => (b ? resolve(b) : reject(new Error('截图失败'))), 'image/jpeg', 0.92);
    });
  }

  /** 录舞台短片。时长按墙上时钟，优先 Mediabunny + WebCodecs 出 mp4，否则 MediaRecorder。 */
  async captureClip(seconds = 8, onTick?: (sec: number) => void): Promise<Blob> {
    if (!this.renderer) throw new Error('舞台未初始化');
    const sec = Math.min(60, Math.max(1, Math.round(Number(seconds)) || 8));
    const canvas = this.renderer.domElement;
    try {
      return await encodeClipWebCodecs(canvas, sec, onTick);
    } catch {
      return recordClipMedia(canvas, sec, onTick);
    }
  }
}

async function encodeClipWebCodecs(
  canvas: HTMLCanvasElement,
  seconds: number,
  onTick?: (sec: number) => void,
): Promise<Blob> {
  if (typeof VideoEncoder === 'undefined') throw new Error('no VideoEncoder');
  const {
    BufferTarget, CanvasSource, Mp4OutputFormat, Output, QUALITY_HIGH,
  } = await import('mediabunny');
  const target = new BufferTarget();
  const output = new Output({ format: new Mp4OutputFormat(), target });
  const source = new CanvasSource(canvas, { codec: 'avc', bitrate: QUALITY_HIGH });
  output.addVideoTrack(source, { frameRate: 30 });
  await output.start();
  const fps = 30;
  const n = Math.round(seconds * fps);
  const frameMs = 1000 / fps;
  const t0 = performance.now();
  for (let i = 0; i < n; i++) {
    const due = t0 + i * frameMs;
    while (performance.now() < due) {
      await new Promise<void>((r) => requestAnimationFrame(() => r()));
    }
    await source.add(i / fps, 1 / fps);
    onTick?.(Math.min(seconds, (performance.now() - t0) / 1000));
  }
  await output.finalize();
  const buf = target.buffer;
  if (!buf) throw new Error('empty mp4');
  return new Blob([buf], { type: 'video/mp4' });
}

function recordClipMedia(
  canvas: HTMLCanvasElement,
  seconds: number,
  onTick?: (sec: number) => void,
): Promise<Blob> {
  const stream = canvas.captureStream(30);
  const mime = [
    'video/webm;codecs=av01',
    'video/webm;codecs=vp9',
    'video/webm;codecs=vp8',
    'video/webm',
  ].find((t) => typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(t))
    || 'video/webm';
  const rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 5_000_000 });
  const chunks: BlobPart[] = [];
  rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
  rec.start(200);
  const t0 = performance.now();
  return new Promise((resolve, reject) => {
    const timer = window.setInterval(() => {
      onTick?.((performance.now() - t0) / 1000);
    }, 200);
    rec.onerror = () => {
      clearInterval(timer);
      reject(new Error('录制失败'));
    };
    rec.onstop = () => {
      clearInterval(timer);
      stream.getTracks().forEach((t) => t.stop());
      resolve(new Blob(chunks, { type: rec.mimeType || mime }));
    };
    window.setTimeout(() => rec.stop(), Math.max(500, seconds * 1000));
  });
}

/** 全局单例：UI 各处共享同一个舞台 */
export const stage = new Stage();
if (import.meta.hot) {
  // Stores and stage plugins retain the singleton. Replace them together on an engine update.
  import.meta.hot.accept(() => window.location.reload());
  import.meta.hot.dispose(() => stage.dispose());
}
// 调试入口（控制台可用）
(window as any).__stage = stage;
