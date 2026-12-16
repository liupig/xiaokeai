/** 后端 API 客户端封装 */

export interface AssetItem {
  id: number;
  kind: 'model' | 'motion' | 'camera';
  name: string;
  label: string;
  path: string;
  fmt: string;
  size: number;
  source: string;
  source_url: string;
  meta: string;
}

export interface MusicTrack {
  name: string;
  path: string;
}

export interface CharacterItem {
  id: number;
  name: string;
  character_life_enabled?: boolean;
  model_asset_id: number;
  persona: string;
  /** 聊天尺度：strict=不接暧昧 | flirt=可撩擦边不露骨 */
  boundary?: string;
  greeting: string;
  voice: string;
  emotion_map: string;
  idle_motion: string;
  /** 角色卡 v2（兼容酒馆）：以下都可选，空串/空数组 = 未填 */
  personality?: string;   // 性格关键词
  scenario?: string;      // 场景背景
  mes_example?: string;   // 对话示例
  greetings?: string;     // JSON[str] 开场白变体
  lorebook?: string;      // JSON[entry] 世界书
  tags?: string;          // JSON[str]
  creator?: string;
  card_version?: string;
  source_format?: string; // native | tavern_v1/v2/v3
  avatar_path?: string;   // 有封面时可用 /api/characters/{id}/avatar
}

interface CharacterAgendaEntry {
  date: string;
  time: string;
  title: string;
  kind: 'work' | 'hobby' | 'rest' | 'social' | 'errand' | 'other';
}

export interface PersonalArtifact {
  topic: 'sound' | 'movement' | 'writing';
  motif: 'rain' | 'dusk' | 'street' | 'window';
  method: 'space' | 'momentum';
  texts?: Record<string, string>;
  notes?: [number, number][];
}

export interface PersonalProject {
  id: string;
  topic: 'sound' | 'movement' | 'writing';
  motif: 'rain' | 'dusk' | 'street' | 'window';
  first_method: 'space' | 'momentum';
  builds_on_previous: boolean;
  started_on: string;
  chapters: {
    day: string;
    kind: 'began' | 'trial' | 'stalled' | 'revision' | 'finished';
    method: 'space' | 'momentum';
    chosen_method?: 'space' | 'momentum';
    draft?: PersonalArtifact;
  }[];
}

export interface PersonalWork extends PersonalProject {
  finished_on: string;
  artifact: PersonalArtifact;
}

export interface AutonomyPolicy {
  daily_model_limit: number;
  quiet_start: number;
  quiet_end: number;
}

export interface CharacterAutonomy {
  enabled: boolean;
  policy?: AutonomyPolicy;
  creative_enabled?: boolean;
  creative?: {
    status: 'ready' | 'working' | 'resting' | 'retry' | 'paused' | 'needs_model';
    draft?: CreativeDocument;
    other_drafts?: CreativeDocument[];
    works?: CreativeDocument[];
    goal?: CreativeGoal;
    past_goals?: CreativeGoal[];
    next_at?: number;
    knowledge?: {
      id: string;
      at: number;
      lesson: string;
      corrected_at?: number;
      source: { kind: 'work'; id: string; at: number; title: string; excerpt: string }
      | { kind: 'stage'; id: string; at: number; activity: AutonomyStageActivity };
    }[];
    activity?: {
      at: number;
      action: 'write' | 'publish' | 'wait' | 'plan' | 'replan' | 'abandon' | 'perform' | 'stage_result' | 'learn';
      reason?: string;
      stage_action?: AutonomyStageActivity;
      outcome?: AutonomyStageOutcome | 'expired';
      evidence?: CreativeEvidence | null;
    }[];
  };
  personal_life?: {
    project: PersonalProject | null;
    works?: PersonalWork[];
  };
  stage_allowed?: boolean;
  stage_ready: boolean;
  stage_action_paths: string[];
  world: { status: 'unknown' | 'observed' | 'conflict'; available_actions: AutonomyStageActivity[]; expires_at?: number };
  biography?: BiographyEntry[];
  personality_evolution?: {
    practice_bias: number;
    history?: { id: string; at: number; before: number; after: number; reason: 'repeated_practice' | 'rollback';
      evidence: BiographyEntry[] }[];
  };
  stage_skills?: Partial<Record<AutonomyStageActivity, {
    readiness: number; samples: number; event_id: string; rolled_back?: boolean;
  }>>;
  stage_active: boolean;
  invite_allowed?: boolean;
  invitation: AutonomyInvitation | null;
  invitation_due: boolean;
  plan?: {
    day: string;
    daily_progress: number;
    daily_target: number;
    weekly_progress: number;
    weekly_target: number;
    carry_practice: boolean;
    next_activity: 'rest' | 'practice' | 'reflect';
  };
  daily_reflection?: { day: string; practice_count: number; reason: 'carry_practice' | 'target_met' };
  long_goal?: {
    motivation: 'build_consistency';
    status: 'active' | 'completed';
    started_on: string;
    earliest_completion: string;
    completed_on?: string;
    target_days: number;
    evidence: { day: string; event_id: string; practice_count: number }[];
    milestones: { day: string; days: number }[];
    adjustments: { day: string; skipped_days: number }[];
  };
  stage_candidate: { activity: AutonomyStageActivity; asset_path: string; capability: 'vmd' } | null;
  stage_history?: {
    id: string;
    at: number;
    activity: AutonomyStageActivity;
    outcome: AutonomyStageOutcome | 'expired';
    retry_after?: number;
  }[];
  goal_target: number;
  goal_progress?: number;
  energy?: number;
  curiosity?: number;
  history?: {
    at: number;
    activity: 'rest' | 'practice' | 'reflect';
    preference_delta: number;
  }[];
}

export interface CreativeDocument {
  id: string;
  title: string;
  purpose: string;
  content: string;
  revision: number;
  updated_at: number;
  finished_at?: number;
  lesson?: string;
}

export interface CreativeEvidence {
  kind: 'draft' | 'revision' | 'publication';
  at: number;
  document_id: string;
  title: string;
  revision: number;
  digest: string;
  excerpt?: string;
}

export interface CreativeGoal {
  id: string;
  title: string;
  motivation: string;
  status: 'active' | 'completed' | 'abandoned';
  target_date: string;
  abandonment_reason?: string;
  milestones: {
    title: string;
    evidence_type: CreativeEvidence['kind'] | 'stage_playback';
    evidence?: CreativeEvidence | { kind: 'stage_playback'; at: number; stage_action: AutonomyStageActivity; receipt_id: string };
  }[];
  adjustments: { at: number; reason: string; previous_target: string; previous_remaining: string[] }[];
}

export type AutonomyStageOutcome = 'completed' | 'interrupted' | 'failed';
export type AutonomyStageActivity = 'stretch' | 'think' | 'look';
export interface BiographyEntry {
  id: string;
  at: number;
  day?: string;
  source: 'user_note' | 'stage' | 'simulation' | 'conversation' | 'creative';
  work_title?: string;
  revision?: number;
  episode_id?: number;
  activity?: AutonomyStageActivity | 'practice';
  outcome?: AutonomyStageOutcome | 'practiced';
  note?: string;
  correction?: string;
}

export interface CharacterCollaboration {
  id: string;
  first_id: number;
  second_id: number;
  status: 'active' | 'cancelled' | 'completed' | 'expired';
  rounds: number;
  round_limit: number;
  events: { round: number; actor_id: number; activity: 'set_goal' | 'practice' | 'reflect' }[];
}
export type AutonomyStageContext = 'idle' | 'dialogue' | 'stage';
export type AutonomyInvitation = { id: string; expires_at: number };
export type AutonomyInvitationResponse = 'accepted' | 'declined';

export interface CharacterLifeJournal {
  agenda?: Record<'today' | 'week' | 'month', CharacterAgendaEntry[]>;
  as_of: string;
  journal_title?: string;
  journal_trace?: string;
  follow_up_on?: string;
  milestones?: { date: string; text: string }[];
  entries?: { date: string; title: string; text: string }[];
  journal_today?: string;
  journal_plan?: string;
  journal_month?: string;
  discussed: { date: string; text: string }[];
}

export interface DownloadTask {
  id: string;
  url: string;
  status: 'pending' | 'fetching' | 'downloading' | 'importing' | 'done' | 'error';
  message: string;
  downloaded: number;
  total: number;
  filename?: string;
  assets?: { id: number; kind: string; label: string }[];
}

export interface OnlineWork {
  work_uuid: string;
  work_name: string;
  introduction: string;
  cover: string;
  author: string;
  downloads: number;
  work_type: 'model' | 'motion';
  url: string;
}

export interface TarotWait {
  next: 'cut' | 'her_draw' | 'reveal' | string;
  sec: number;
}

export type ChatEvent =
  | { type: 'text'; delta: string }
  | { type: 'speech'; id: string; text: string; tts_text?: string; duplex_cmd: string; sentence_type: string; kind?: string }
  | { type: 'duplex'; delayed_sec: number }
  | { type: 'duplex_decision'; duplex_cmd: string }
  | { type: 'emo'; value: string }
  | { type: 'act'; value: string }
  | { type: 'dance'; value: string }
  | { type: 'cam'; value: string }
  | { type: 'expr'; value: string }
  | { type: 'intent'; value: string }
  | { type: 'motion'; value: string }
  | { type: 'outfit'; value: string }
  | { type: 'param'; value: string }
  | { type: 'preset'; value: string }
  | { type: 'stand'; value: string }
  | { type: 'error'; code: string; message: string }
  | { type: 'done'; full_text: string }
  | { type: 'meta'; user_id?: number | null; message_id?: number | null }
  | { type: 'tarot'; action: string; wait?: TarotWait | null; session: TarotSession }
  | { type: 'picture'; url: string; name: string }
  | { type: 'drawing'; name: string };

export interface ChatMessageRow {
  id?: number;
  role: string;
  content: string;
  full_content?: string;
  kind?: string;
  created_at?: string;
  when?: string;
}

export interface TalkLogLine {
  t: string;
  kind: string;
  kind_cn?: string;
  text: string;
}

export interface ChatExtra {
  latency_id?: string;
  channel?: 'personal' | 'live';
  viewer_id?: string;
  viewer_name?: string;
  live_session_id?: string;
  scene_id?: string;
  scene_text?: string;
  scene_title?: string;
  scene_conflict?: string;
  scene_opening?: string;
  scene_cam?: string;
  scene_intent?: string;
  scene_background?: string;
  scene_avoid?: string;
  scene_salt?: string;
  scene_resume?: string;
  variation?: string;
  reroll?: boolean;
  codewatch_phase?: string;
  codewatch_title?: string;
  codewatch_tools?: string;
  codewatch_project?: string;
  codewatch_source?: string;
}

export interface MemoryFact {
  id: string;
  character_id: number;
  kind: string;
  kind_cn: string;
  content: string;
  importance: number;
  pinned: boolean;
  speaker?: string;
  source_message_id?: number;
  emotion?: string;
  emotion_intensity?: number;
  created_at: string;
  updated_at: string;
}

export interface PinnedLine {
  id: string;
  character_id: number;
  message_id: number;
  role: string;
  content: string;
  kind: string;
  created_at: string;
}

export interface MemoryEpisode {
  id: string;
  character_id: number;
  summary: string;
  key_events: number[];
  created_at: string;
}

export interface SceneCard {
  id: string;
  title: string;
  setting: string;
  conflict: string;
  opening: string;
  cam: string;
  intent: string;
  background?: string;
}

export interface KeepsakeItem {
  id: number;
  character_id: number;
  kind: 'still' | 'clip' | string;
  url: string;
  mime: string;
  caption: string;
  quote: string;
  created_at: string;
}

export interface TavernCard { id: string; face: string }
export interface TavernSeat { id: string; alive: boolean; cards: number; pulls: number; out?: boolean; finish?: number }
export interface TavernShow {
  kind: 'reveal' | 'clear';
  who?: string;
  actor?: string;
  caller?: string;
  cards?: string[];
  honest?: boolean;
  shooter?: string;
  hit?: boolean;
}
export interface TavernNote {
  seq: number;
  t: string;
  line?: string;
  scripted?: boolean;
  beats?: { verdict?: string; rite?: string; end?: string };
  who?: string;
  n?: number;
  face?: string;
  actor?: string;
  caller?: string;
  cards?: string[];
  honest?: boolean;
  shooter?: string;
  hit?: boolean;
  follow?: boolean;
  seated?: string[];
  dealt?: boolean;
}
export interface TavernPlace {
  id: string;
  place: number;
  points: number;
  tag?: string;
  rank?: number;
}
export interface TavernScore {
  played: number;
  wins: number;
  points: number;
}
export interface TavernState {
  phase: 'idle' | 'act' | 'name' | 'show' | 'over';
  table?: string;
  turn?: string;
  winner?: string;
  places?: TavernPlace[];
  board?: Record<string, TavernScore>;
  coin_delta?: number;
  balance_milli?: number;
  her_name?: string;
  deck?: string;
  faces?: string[];
  round?: number;
  pile?: { actor: string; n: number } | null;
  show?: TavernShow | null;
  note?: TavernNote | null;
  you?: { alive: boolean; pulls: number; hand: TavernCard[] };
  seats?: TavernSeat[];
}

export interface TarotCard {
  id: string;
  name: string;
  file: string;
  url: string;
  has_art: boolean;
  arcana: string;
  suit: string;
  reversed: boolean;
  hint: string;
  position: string;
  index: number;
  back_url: string;
  back_ready: boolean;
  fan_index?: number;
  clarifier?: boolean;
}

export type TarotPhase =
  | 'off'
  | 'intent'
  | 'shuffle'
  | 'cut'
  | 'pick'
  | 'placed'
  | 'open'
  | 'synth'
  | 'linger';

export interface TarotPlay {
  id: string;
  group: string;
  title: string;
  n: number;
  layout: 'row' | 'choice' | 'celtic' | string;
  positions: string[];
  index?: number;
}

export interface TarotSession {
  active: boolean;
  spread: string;
  title?: string;
  layout?: string;
  question: string;
  phase?: TarotPhase | string;
  cards: TarotCard[];
  fan?: TarotCard[];
  picked?: number[];
  revealed?: number[];
  focus: number | null;
  dealt_at: number;
  last_text?: string;
  disclaimer?: boolean;
  exited?: boolean;
  step?: number;
  need?: number;
  can_continue?: boolean;
  can_cut?: boolean;
  can_pick?: boolean;
  can_her_draw?: boolean;
  can_clarifier?: boolean;
  hint?: string;
  clarifier_used?: boolean;
  done?: boolean;
  want_synth?: boolean;
  all_revealed?: boolean;
  last_action?: string;
  wait?: TarotWait | null;
  can_pick_play?: boolean;
  plays?: TarotPlay[];
}

export interface TarotIntentResult {
  action: 'draw' | 'dismiss' | 'keep' | 'none' | 'cut' | 'place' | 'clarifier' | 'reveal' | 'pick' | 'offer';
  session: TarotSession;
}

export interface CodewatchHooks {
  installed: boolean;
  hooks_json?: string;
  script?: string;
}

export type CodewatchSourceId = 'cursor' | 'codex' | 'cc' | 'lingma' | 'trae' | 'comate';

export interface CodewatchSource {
  id: CodewatchSourceId;
  label: string;
  short: string;
  found: boolean;
  active: boolean;
  on?: boolean;
}

export interface CoinState {
  balance_milli: number;
  balance: number;
  multiplier: number;
  gpu?: number;
  vram_gb?: number;
  per_min: number;
  streak_sec: number;
  gained_milli: number;
  wish_sec?: number;
  wish_left?: number;
  address?: string;
}

export interface CoinPayResult extends CoinState {
  note: string;
}

export interface CoinRedeemResult extends CoinState {
  from: string;
  received_milli: number;
}

export interface CoinTier {
  from_sec: number;
  until_sec: number;
  multiplier: number;
  per_min: number;
}

export interface CoinPreview {
  sec: number;
  multiplier: number;
  gpu?: number;
  vram_gb?: number;
  per_min: number;
  earned_milli: number;
  ladder: CoinTier[];
}

export interface LiveDanmaku {
  seq: number;
  msg_id: string;
  kind: 'comment' | 'gift' | 'like' | 'follow' | 'control';
  nickname: string;
  content: string;
  gift?: string;
  count?: number;
  source?: string;
  ts?: number;
}

export interface LiveDeskSnap {
  ok?: boolean;
  on_air: boolean;
  missing?: string[];
  segment?: { id: string; index?: number; left?: number };
  budget?: { spent_cny?: number; cap_cny?: number; tokens?: number; tripped?: boolean };
  health?: { uptime_sec?: number; last_error?: string; llm_failures?: number; degraded?: boolean };
  bilibili?: { state?: string; error?: string; anchor?: string; room_id?: string; reconnects?: number };
  douyin?: { callback?: string; room_id?: string; last_ago?: number };
  events?: Array<{
    seq: number; platform: string; kind: string; nickname: string; content: string;
    gift?: string; count?: number;
  }>;
  regulars?: number;
  wishes?: number;
  ai_label?: boolean;
  schedule?: string;
  community?: string;
  queue?: number;
  processing?: {
    intake?: { accepted?: number; duplicate?: number };
    expired?: number; overflow?: number; playback_failures?: number; generating?: boolean;
  };
  turn?: { id: string; text: string; cue: string; act?: string; interrupt?: boolean } | null;
}

export interface LiveDouyinFeed {
  listening: boolean;
  room: string;
  web_rid: string;
  room_id: string;
  error: string;
  seq: number;
  items?: LiveDanmaku[];
}

export interface WatchContract {
  task: string;
  focus: string;
  talk: 'more' | 'normal' | 'quiet';
  revision: number;
  command: string;
  observed: string;
  spoken: string;
  feedback: string;
}

export interface GlanceAlong {
  on: boolean;
  seq: number;
  text: string;
  character_id: number;
  contract?: WatchContract;
}

export interface GlancePower {
  along: boolean;
  eyes: 'up' | 'down' | 'starting' | 'remote';
  message: string;
  character_id: number;
  contract?: WatchContract;
}

export interface CodewatchStatus {
  watching: boolean;
  phase: 'idle' | 'started' | 'working' | 'done';
  source: CodewatchSourceId;
  title: string;
  project: string;
  tool: string;
  tools?: string[];
  hint: string;
  seq: number;
  changed_at?: number;
  cursor_found?: boolean;
  cursor_home?: boolean;
  sources?: CodewatchSource[];
  enabled?: CodewatchSourceId[];
  hooks?: CodewatchHooks;
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  if (!resp.ok) {
    let detail = `${resp.status}`;
    try {
      const body = await resp.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch { /* 保留状态码 */ }
    throw new Error(detail);
  }
  return resp.json() as Promise<T>;
}

/** TTS 不要走前端反代：Vite / 打包版 pack_web 都会把 PCM 攒包，播出来一字一顿。 */
function speechTtsUrl(): string {
  if (window.location.pathname.endsWith('/live-lab.html')) {
    return import.meta.env.DEV
      ? `${import.meta.env.VITE_LIVE_LAB_BACKEND || 'http://127.0.0.1:8610'}/api/speech/tts`
      : '/api/speech/tts';
  }
  if (import.meta.env.DEV) return 'http://127.0.0.1:8600/api/speech/tts';
  const { protocol, hostname, port } = window.location;
  if (port === '5211') return `${protocol}//${hostname}:5201/api/speech/tts`;
  if (port === '9615') return `${protocol}//${hostname}:9610/api/speech/tts`;
  return '/api/speech/tts';
}

/** 把 assets 相对路径编成浏览器能请求的 URL（中文、空格、反斜杠都能找到文件）。 */
export function encodeAssetPath(rel: string): string {
  return rel
    .replace(/\\/g, '/')
    .replace(/^\/+/, '')
    .split('/')
    .filter(Boolean)
    .map((seg) => {
      try {
        return encodeURIComponent(decodeURIComponent(seg));
      } catch {
        return encodeURIComponent(seg);
      }
    })
    .join('/');
}

export type JourneyMode = 'full' | 'memories' | 'fixed';
export interface JourneyThread {
  id: string;
  character_id: number;
  text: string;
  source_id: string;
  created: number;
  due: number;
  last_recalled: number;
  status: 'open' | 'done';
}
export interface JourneyState {
  character_id: number;
  mode: JourneyMode;
  known_since: number;
  known_days: number;
  summary: string;
  memory_count: number;
  chapter: { id: string; number: number; progress: number; floor: number; next_at: number | null; next_id: string | null };
  ai_level: { level: number; xp: number; floor: number; next_at: number };
  affection: { value: number; stage: string; number: number; floor: number; next_at: number | null; path: 'card' | 'romance' };
  inner_story: { value: number; unlocked_count: number; total: number; entries: { id: string; at: number; title: string; text: string; unlocked: boolean }[] };
  gifts: { item_id: string; item_name: string | null; price: number; affection: number; created: number; count: number }[];
  preferences: { id: string; name: string }[];
  autonomy: { self_note: string; preference_reason: string; current_mood: string; personal_value: string; revision: number; forming: boolean; error: string; retry_at: number };
  rules: { memories_per_day: number; activities_per_day: number; gift_xp_repeat: number[]; gift_affection_repeat: number[] };
  rewards: { id: string; kind: string; title: string; text: string; coin: number; created: number; claimed: number }[];
  returns: { id: string; item_id: string; name: string; icon: string; text: string; created: number }[];
  sets: { id: string; name: string; items: string[]; coin: number; complete: boolean; unlocked: boolean; owned: number }[];
  coin_granted_now: { id: string; title: string; coin: number }[];
  threads: JourneyThread[];
  recorded?: boolean;
  reward?: JourneyReward;
}
export interface JourneyReward {
  affection_gained: number;
  ai_xp_gained: number;
  level_up: boolean;
  new_level: number;
  affection_stage_up: boolean;
  affection_stage: string;
  inner_unlocked: string[];
  preference_matched?: boolean;
  return_gift?: { id: string; name: string; icon: string; text: string } | null;
  first_of_kind?: boolean;
  item_id?: string;
}

export const api = {
  assetUrl(asset: AssetItem): string {
    const url = `/assets/${encodeAssetPath(asset.path)}`;
    return asset.fmt === 'model3' ? `${url}?v=${asset.size}` : url;
  },

  listAssets(kind?: string) {
    return request<AssetItem[]>(`/api/assets${kind ? `?kind=${kind}` : ''}`);
  },
  rescanAssets() {
    return request<{ created: number }>('/api/assets/rescan', { method: 'POST' });
  },
  importAsset(file: File) {
    const form = new FormData();
    form.append('file', file);
    return request<AssetItem[]>('/api/assets/import', { method: 'POST', body: form });
  },
  deleteAsset(id: number, removeFiles = false) {
    return request(`/api/assets/${id}?remove_files=${removeFiles}`, { method: 'DELETE' });
  },
  updateAsset(id: number, patch: { label?: string; category?: string; review_status?: string }) {
    return request<AssetItem>(`/api/assets/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    });
  },
  recategorizeMotions() {
    return request<{ updated: number }>('/api/assets/recategorize', { method: 'POST' });
  },
  listMusic() {
    return request<MusicTrack[]>('/api/assets/music');
  },

  listCharacters() {
    return request<CharacterItem[]>('/api/characters');
  },
  createCharacter(char: Partial<CharacterItem>) {
    return request<CharacterItem>('/api/characters', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(char),
    });
  },
  updateCharacter(char: CharacterItem) {
    return request<CharacterItem>(`/api/characters/${char.id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(char),
    });
  },
  deleteCharacter(id: number) {
    return request(`/api/characters/${id}`, { method: 'DELETE' });
  },
  importCharacter(file: File) {
    const form = new FormData();
    form.append('file', file);
    return request<CharacterItem>('/api/characters/import', {
      method: 'POST',
      body: form,
    });
  },
  characterExportUrl(id: number) {
    return `/api/characters/${id}/export`;
  },
  characterAvatarUrl(id: number) {
    return `/api/characters/${id}/avatar`;
  },
  characterLifeJournal(id: number, signal: AbortSignal) {
    return request<{ enabled: boolean; journal: CharacterLifeJournal | null }>(
      `/api/characters/${id}/life-journal`, { method: 'POST', signal });
  },
  characterAutonomy(id: number, signal: AbortSignal) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy`, { signal });
  },
  saveBiography(id: number, text: string, entry?: string) {
    const path = entry ? `/${encodeURIComponent(entry)}` : '';
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/biography${path}`, {
      method: entry ? 'PUT' : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
  },
  linkBiographyEpisode(id: number, episodeId: number) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/biography/episode/${episodeId}`, {
      method: 'POST',
    });
  },
  deleteBiography(id: number, entry: string) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/biography/${encodeURIComponent(entry)}`, {
      method: 'DELETE',
    });
  },
  correctAutonomyKnowledge(id: number, entry: string, text: string) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/knowledge/${encodeURIComponent(entry)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
  },
  forgetAutonomyKnowledge(id: number, entry: string) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/knowledge/${encodeURIComponent(entry)}`, {
      method: 'DELETE',
    });
  },
  rollbackEvolution(id: number, evidenceId: string, activity?: AutonomyStageActivity) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/rollback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: activity ? 'skill' : 'personality', evidence_id: evidenceId, activity }),
    });
  },
  characterCollaborations(id: number, signal?: AbortSignal) {
    return request<CharacterCollaboration[]>(`/api/characters/${id}/autonomy/collaborations`, { signal });
  },
  startCharacterCollaboration(id: number, partnerId: number) {
    return request<CharacterCollaboration>(`/api/characters/${id}/autonomy/collaborations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ partner_id: partnerId, authorize_both: true }),
    });
  },
  cancelCharacterCollaboration(id: number, collaborationId: string) {
    return request<CharacterCollaboration>(
      `/api/characters/${id}/autonomy/collaborations/${encodeURIComponent(collaborationId)}`, { method: 'DELETE' });
  },
  setCharacterAutonomy(id: number, enabled: boolean) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
  },
  setCharacterCreativeWork(id: number, enabled: boolean) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/creative`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
  },
  setCharacterAutonomyPolicy(id: number, policy: AutonomyPolicy) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/policy`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(policy),
    });
  },
  setCharacterAutonomyStage(id: number, enabled: boolean) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/stage`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
  },
  setCharacterAutonomyInvitation(id: number, enabled: boolean) {
    return request<CharacterAutonomy>(`/api/characters/${id}/autonomy/invitation`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
  },
  checkAutonomyInvitation(id: number) {
    return request<{ invitation: AutonomyInvitation | null }>(
      `/api/characters/${id}/autonomy/invitation/check`, { method: 'POST', signal: AbortSignal.timeout(3500) });
  },
  answerAutonomyInvitation(id: number, invitationId: string, response: AutonomyInvitationResponse) {
    return request<{ accepted: boolean }>(
      `/api/characters/${id}/autonomy/invitation/${encodeURIComponent(invitationId)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ response }),
        signal: AbortSignal.timeout(3500),
      },
    );
  },
  setAutonomyStageContext(id: number, source: string, sequence: number, kind: AutonomyStageContext,
                          motionPaths?: string[]) {
    return request<{ accepted: boolean }>(`/api/characters/${id}/autonomy/stage/context`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source, sequence, kind, motion_paths: motionPaths }),
      signal: AbortSignal.timeout(3500),
    });
  },
  claimAutonomyStage(id: number, activity: AutonomyStageActivity, signal: AbortSignal) {
    return request<{ action: { id: string; activity: AutonomyStageActivity; lease_seconds: number } | null }>(
      `/api/characters/${id}/autonomy/stage/claim?activity=${encodeURIComponent(activity)}`,
      { method: 'POST', signal });
  },
  finishAutonomyStage(id: number, action: string, outcome: AutonomyStageOutcome, signal: AbortSignal) {
    return request<{ outcome: AutonomyStageOutcome | 'expired' }>(
      `/api/characters/${id}/autonomy/stage/${encodeURIComponent(action)}/result`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ outcome }),
        signal,
      });
  },
  setCharacterLifeEnabled(id: number, enabled: boolean) {
    return request<{ enabled: boolean }>(`/api/characters/${id}/life-journal/enabled`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
  },
  speakGreeting(id: number) {
    return request<{ spoken: boolean; text: string; message_id: number | null }>(
      `/api/characters/${id}/greeting`, { method: 'POST' });
  },

  getCamReview() {
    return request<{ version: number; updated_at: string; verdicts: Record<string, string>; path?: string }>(
      '/api/review/cam');
  },
  putCamReview(verdicts: Record<string, string>) {
    return request<{ version: number; updated_at: string; verdicts: Record<string, string>; path?: string }>(
      '/api/review/cam', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ verdicts }),
      });
  },
  putHeadAutoReview(name: string, label: string, samples: { combo_id: string; ratio: number; verdict: string }[]) {
    return request<{ ok: boolean; path: string; count: number }>('/api/review/head-auto', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, label, samples }),
    });
  },

  getSettings() {
    return request<Record<string, any>>('/api/settings');
  },
  getContent() {
    return request<{
      packed: boolean; path: string; ok: boolean;
      found?: Record<string, boolean>; message?: string; restart?: boolean;
    }>('/api/settings/content');
  },
  setContent(path: string) {
    return request<{
      packed: boolean; path: string; ok: boolean; restart?: boolean; message?: string;
      found?: Record<string, boolean>;
    }>('/api/settings/content', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path }),
    });
  },
  testLlm(conf: Record<string, any>) {
    return request<{ ok: boolean; message: string }>('/api/settings/test_llm', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(conf),
    });
  },
  async streamOmniTest(
    body: {
      text: string;
      mode: 'chat' | 'speech';
      image_b64?: string;
      chat_url?: string;
      realtime_host?: string;
      api_key?: string;
      model?: string;
      llm_api_key?: string;
      llm_base_url?: string;
    },
    onEvent: (ev: Record<string, any>) => void,
    signal?: AbortSignal,
  ) {
    const resp = await fetch('/api/omni/test', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    });
    if (!resp.ok || !resp.body) {
      let detail = `omni ${resp.status}`;
      try {
        const bodyJson = await resp.json();
        detail = bodyJson.detail ?? JSON.stringify(bodyJson);
      } catch { /* keep */ }
      throw new Error(detail);
    }
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      let idx: number;
      while ((idx = buf.indexOf('\n\n')) !== -1) {
        const chunk = buf.slice(0, idx);
        buf = buf.slice(idx + 2);
        const line = chunk.split('\n').find((l) => l.startsWith('data:'));
        if (!line) continue;
        try {
          onEvent(JSON.parse(line.slice(5).trim()));
        } catch { /* 忽略坏帧 */ }
      }
    }
  },
  updateSettings(patch: Record<string, any>) {
    return request<Record<string, any>>('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    });
  },

  getVoices() {
    return request<{ id: string; label: string; engine: string }[]>('/api/speech/voices');
  },
  getSpeechStatus(language = "") {
    return request<{
      asr: { available: boolean; installed?: boolean; ready: boolean; downloading?: boolean;
             progress?: number; message: string };
      tts: { available: boolean; ready: boolean; loading?: boolean; downloading?: boolean;
             gpu?: boolean; device?: string; size?: string; message: string;
             sizes?: Record<string, { installed: boolean; label: string; gb: string }> };
      tera: { installed: boolean; ready: boolean; loading: boolean; downloading: boolean; gpu_runtime: boolean; gpu_downloading: boolean; message: string; url: string };
    }>(`/api/speech/status?language=${encodeURIComponent(language)}`);
  },
  downloadTera() {
    return request<{ ok: boolean }>('/api/speech/tera/download', { method: 'POST' });
  },
  downloadTeraGpu() {
    return request<{ ok: boolean }>('/api/speech/tera/gpu-runtime', { method: 'POST' });
  },
  warmupTera() {
    return request<{ ok: boolean }>('/api/speech/tera/warmup', { method: 'POST' });
  },
  warmupSpeech(target: 'asr' | 'tts' | 'all' = 'all', qwenSize?: string) {
    return request<{ ok: boolean; message: string }>(
      '/api/speech/warmup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target, qwen_size: qwenSize || '' }),
      });
  },

  searchOnline(keyword: string, kind: 'model' | 'motion', page = 1) {
    return request<{ total: number; items: OnlineWork[] }>(
      `/api/download/search?keyword=${encodeURIComponent(keyword)}&kind=${kind}&page=${page}`);
  },
  createDownload(url: string, category = '') {
    return request<{ task_id: string }>('/api/download', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, category }),
    });
  },
  getDownloadTask(taskId: string) {
    return request<DownloadTask>(`/api/download/tasks/${taskId}`);
  },
  listDownloadTasks() {
    return request<DownloadTask[]>('/api/download/tasks');
  },

  getChatHistory(characterId: number) {
    return request<ChatMessageRow[]>(`/api/chat/history/${characterId}`);
  },
  getTalkLog(limit = 400) {
    return request<{ when: string; lines: TalkLogLine[] }>(`/api/chat/talk-log?limit=${limit}`);
  },
  classifyIngress(body: {
    text: string; busy: 'dance' | 'speech' | 'generate';
    last_user?: string; last_assistant?: string;
  }) {
    return request<{ act: 'drop' | 'hold' | 'cut' }>('/api/chat/ingress', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  },
  recordChatPlaybackLatency(latencyId: string, stages: Record<string, number>) {
    return fetch('/api/chat/playback-latency', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ latency_id: latencyId, stages_ms: stages }),
    });
  },
  clearChatHistory(characterId: number) {
    return request(`/api/chat/history/${characterId}`, { method: 'DELETE' });
  },
  patchChatMessage(messageId: number, content: string) {
    return request<ChatMessageRow | { ok: boolean; deleted?: boolean }>(
      `/api/chat/message/${messageId}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content }),
      },
    );
  },

  listMemory(characterId: number) {
    return request<MemoryFact[]>(`/api/modules/memory/facts/${characterId}`);
  },
  saveMemory(body: Partial<MemoryFact> & { character_id: number; content: string }) {
    return request<MemoryFact>('/api/modules/memory/facts', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  },
  deleteMemory(characterId: number, factId: string) {
    return request(`/api/modules/memory/facts/${characterId}/${encodeURIComponent(factId)}`, { method: 'DELETE' });
  },
  listPins(characterId: number) {
    return request<PinnedLine[]>(`/api/modules/memory/pins/${characterId}`);
  },
  pinMessage(characterId: number, messageId: number) {
    return request<PinnedLine>('/api/modules/memory/pins', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, message_id: messageId }),
    });
  },
  unpinMessage(characterId: number, pinId: string) {
    return request(`/api/modules/memory/pins/${characterId}/${encodeURIComponent(pinId)}`, { method: 'DELETE' });
  },
  listEpisodes(characterId: number) {
    return request<MemoryEpisode[]>(`/api/modules/memory/episodes/${characterId}`);
  },
  deleteEpisode(characterId: number, episodeId: string) {
    return request(`/api/modules/memory/episodes/${characterId}/${encodeURIComponent(episodeId)}`, { method: 'DELETE' });
  },

  journeyState(characterId: number) {
    return request<JourneyState>(`/api/modules/journey/${characterId}`, { signal: AbortSignal.timeout(8000) });
  },
  journeyMode(characterId: number, mode: JourneyMode) {
    return request<JourneyState>('/api/modules/journey/mode', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, mode }),
    });
  },
  journeySummary(characterId: number, summary: string) {
    return request<JourneyState>('/api/modules/journey/summary', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, summary }),
    });
  },
  journeyPath(characterId: number, path: 'card' | 'romance') {
    return request<JourneyState>('/api/modules/journey/path', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, path }),
    });
  },
  journeyEvent(characterId: number, kind: 'activity' | 'touch', sourceId: string) {
    return request<JourneyState>('/api/modules/journey/events', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, kind, source_id: sourceId }),
    });
  },
  journalThreads(characterId: number, signal?: AbortSignal) {
    return request<JourneyThread[]>(`/api/modules/journey/journal-threads/${characterId}`, { signal });
  },
  followLifeJournal(characterId: number, text: string) {
    return request<JourneyThread>('/api/modules/journey/journal-threads', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, text }),
    });
  },
  journeyThread(characterId: number, text: string, dueDays = 7) {
    return request<JourneyThread>('/api/modules/journey/threads', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, text, due_days: dueDays }),
    });
  },
  journeyThreadDone(characterId: number, threadId: string) {
    return request<JourneyState>(`/api/modules/journey/threads/${encodeURIComponent(threadId)}/done?character_id=${characterId}`, { method: 'PUT' });
  },
  journeyThreadDelete(characterId: number, threadId: string) {
    return request(`/api/modules/journey/threads/${encodeURIComponent(threadId)}?character_id=${characterId}`, { method: 'DELETE' });
  },
  journeyReset(characterId: number) {
    return request(`/api/modules/journey/${characterId}`, { method: 'DELETE' });
  },

  listScenes() {
    return request<SceneCard[]>('/api/modules/scenes/cards');
  },
  getCurrentScene(characterId: number, opts?: {
    lastUserAt?: number;
    seedId?: string;
    seedBackground?: string;
    seedDay?: string;
    fresh?: boolean;
  }) {
    const q = new URLSearchParams();
    if (opts?.lastUserAt) q.set('last_user_at', String(opts.lastUserAt));
    if (opts?.seedId) q.set('seed_id', opts.seedId);
    if (opts?.seedBackground) q.set('seed_background', opts.seedBackground);
    if (opts?.seedDay) q.set('seed_day', opts.seedDay);
    if (opts?.fresh) q.set('fresh', 'true');
    const qs = q.toString();
    return request<{
      card: SceneCard | null;
      rotated: boolean;
      assigned_day: string;
      next_rotate_at: number;
    }>(`/api/modules/scenes/current/${characterId}${qs ? `?${qs}` : ''}`);
  },
  putCurrentScene(characterId: number, card: SceneCard, assignedDay?: string) {
    return request<{ card: SceneCard; rotated: boolean; assigned_day: string }>(
      '/api/modules/scenes/current', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          character_id: characterId,
          id: card.id || '',
          title: card.title || '',
          setting: card.setting || '',
          conflict: card.conflict || '',
          opening: card.opening || '',
          cam: card.cam || 'half',
          intent: card.intent || 'look',
          background: card.background || '',
          assigned_day: assignedDay || '',
        }),
      });
  },
  generateTonight(characterId: number) {
    return request<SceneCard>('/api/modules/scenes/tonight', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },

  rewindChat(characterId: number, messageId: number, inclusive = false) {
    return request<{ ok: boolean; removed: number; messages: ChatMessageRow[] }>(
      '/api/modules/rewrite/rewind', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ character_id: characterId, message_id: messageId, inclusive }),
      });
  },
  dropChatMessage(characterId: number, messageId: number) {
    return request('/api/modules/rewrite/drop', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, message_id: messageId }),
    });
  },

  listKeepsakes(characterId: number) {
    return request<KeepsakeItem[]>(`/api/modules/keepsakes/${characterId}`);
  },
  async uploadKeepsake(characterId: number, file: Blob, opts: {
    kind: 'still' | 'clip'; filename: string; caption?: string; quote?: string;
  }) {
    const form = new FormData();
    form.append('character_id', String(characterId));
    form.append('kind', opts.kind);
    form.append('caption', opts.caption || '');
    form.append('quote', opts.quote || '');
    form.append('file', file, opts.filename);
    return request<KeepsakeItem>('/api/modules/keepsakes', { method: 'POST', body: form });
  },
  deleteKeepsake(id: number) {
    return request(`/api/modules/keepsakes/${id}`, { method: 'DELETE' });
  },

  tarotCatalog() {
    return request<{
      back_url: string;
      cards: TarotCard[];
      art_count: number;
      total: number;
    }>('/api/modules/tarot/catalog');
  },
  tarotIntent(characterId: number, text: string, question = '') {
    return request<TarotIntentResult>('/api/modules/tarot/intent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, text, question }),
    });
  },
  tarotBegin(characterId: number, spread: string, question = '') {
    return request<TarotIntentResult>('/api/modules/tarot/begin', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, spread, question, redeal: true }),
    });
  },
  tarotDraw(characterId: number, spread: string, question = '') {
    return request<TarotIntentResult>('/api/modules/tarot/draw', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, spread, question, redeal: true }),
    });
  },
  tarotReadyCut(characterId: number) {
    return request<TarotSession>('/api/modules/tarot/ready-cut', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotCut(characterId: number, entropy = '') {
    return request<TarotSession>('/api/modules/tarot/cut', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, entropy }),
    });
  },
  tarotPick(characterId: number, fanIndex: number) {
    return request<TarotSession>('/api/modules/tarot/pick', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, fan_index: fanIndex }),
    });
  },
  tarotHerDraw(characterId: number) {
    return request<TarotSession>('/api/modules/tarot/her-draw', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotReveal(characterId: number, index: number) {
    return request<TarotSession>('/api/modules/tarot/reveal', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, index }),
    });
  },
  tarotClarifier(characterId: number, host: number | null = null) {
    return request<TarotSession>('/api/modules/tarot/clarifier', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, host }),
    });
  },
  tarotLinger(characterId: number) {
    return request<TarotSession>('/api/modules/tarot/linger', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotSynth(characterId: number) {
    return request<TarotSession>('/api/modules/tarot/synth', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotSynthDone(characterId: number) {
    return request<TarotSession>('/api/modules/tarot/synth-done', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotSeal(characterId: number) {
    return request<TarotSession>('/api/modules/tarot/seal', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotPlays() {
    return request<{ plays: TarotPlay[] }>('/api/modules/tarot/plays');
  },
  tarotFocus(characterId: number, index: number | null) {
    return request<TarotSession>('/api/modules/tarot/focus', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, index }),
    });
  },
  tarotDismiss(characterId: number) {
    return request<TarotIntentResult>('/api/modules/tarot/dismiss', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tarotSession(characterId: number) {
    return request<TarotSession>(`/api/modules/tarot/session/${characterId}`);
  },

  tavernState(characterId: number) {
    return request<TavernState>(`/api/modules/tavern/state?character_id=${characterId}`);
  },
  tavernStart(characterId: number, herName: string, deck = 'rose') {
    return request<TavernState>('/api/modules/tavern/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, her_name: herName, deck }),
    });
  },
  tavernName(characterId: number, face: string) {
    return request<TavernState>('/api/modules/tavern/name', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, face }),
    });
  },
  tavernPlay(characterId: number, cards: string[]) {
    return request<TavernState>('/api/modules/tavern/play', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId, cards }),
    });
  },
  tavernCall(characterId: number) {
    return request<TavernState>('/api/modules/tavern/call', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tavernAck(characterId: number) {
    return request<TavernState>('/api/modules/tavern/ack', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tavernNext(characterId: number) {
    return request<TavernState>('/api/modules/tavern/next', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tavernEnd(characterId: number) {
    return request<TavernState>('/api/modules/tavern/end', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  tavernStep(characterId: number) {
    return request<TavernState>('/api/modules/tavern/step', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },

  glanceAlong() {
    return request<GlanceAlong>('/api/modules/glance/along');
  },
  glancePower() {
    return request<GlancePower>('/api/modules/glance/power');
  },
  glancePowerSet(on: boolean, characterId: number) {
    return request<GlancePower>('/api/modules/glance/power', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ on, character_id: characterId }),
    });
  },
  glanceAlongAck(seq: number, status: 'completed' | 'failed' | 'interrupted' | 'displayed' = 'completed') {
    return request<GlanceAlong>('/api/modules/glance/along/ack', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ seq, status }),
    });
  },
  glanceLabOpen() {
    return request<{ ok: boolean; url: string }>('/api/modules/glance/lab/open', { method: 'POST' });
  },
  liveDouyinFeed(after = 0) {
    return request<LiveDouyinFeed>(`/api/modules/live/douyin/feed?after=${after}`);
  },
  liveDouyinListen(room: string) {
    return request<LiveDouyinFeed>('/api/modules/live/douyin/listen', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ room }),
    });
  },
  liveDouyinStop() {
    return request<LiveDouyinFeed>('/api/modules/live/douyin/stop', { method: 'POST' });
  },
  liveDesk(busy = 0, characterId = 0) {
    return request<LiveDeskSnap>(`/api/modules/live/desk?busy=${busy ? 1 : 0}&character_id=${characterId}`);
  },
  liveOn(characterId: number) {
    return request<LiveDeskSnap>('/api/modules/live/on', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },
  liveOff() {
    return request<LiveDeskSnap>('/api/modules/live/off', { method: 'POST' });
  },
  liveClaim(turnId: string, playerId: string) {
    return request<{ ok: boolean }>('/api/modules/live/claim', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ turn_id: turnId, player_id: playerId }),
    });
  },
  liveAck(turnId: string, outcome: 'completed' | 'displayed' | 'interrupted' | 'failed' = 'completed', playerId = '', text = '') {
    return request<{ ok: boolean }>('/api/modules/live/ack', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ turn_id: turnId, outcome, player_id: playerId, text }),
    });
  },
  liveBiliStart() {
    return request<{ ok: boolean; error?: string }>('/api/modules/live/bilibili/start', { method: 'POST' });
  },
  liveBiliStop() {
    return request<{ ok: boolean }>('/api/modules/live/bilibili/stop', { method: 'POST' });
  },
  liveBiliQrCreate() {
    return request<{ ok: boolean; qrcode_key: string; image: string; expires_in: number }>(
      '/api/modules/live/bilibili/login/qrcode', { method: 'POST' },
    );
  },
  liveBiliQrPoll(qrcodeKey: string) {
    return request<{
      ok: boolean; state: 'waiting' | 'scanned' | 'expired' | 'done';
      room_id?: string; anchor?: string; live?: unknown; error?: string;
    }>('/api/modules/live/bilibili/login/poll', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ qrcode_key: qrcodeKey }),
    });
  },
  liveMetrics(sessionId: string) {
    return request<{
      session_id: string; events: number; comments: number; turns: number;
      acks: Record<string, number>; model_failures: number;
      source_to_turn_avg_sec: number; source_to_turn_max_sec: number;
    }>(`/api/modules/live/sessions/${encodeURIComponent(sessionId)}/metrics`);
  },
  liveRehearsal(content: string) {
    return request<{ ok: boolean }>('/api/modules/live/rehearsal', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, kind: 'comment', nickname: '彩排' }),
    });
  },
  liveCue(act: string) {
    return request<{ ok: boolean }>('/api/modules/live/cue', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ act }),
    });
  },
  codewatchStatus() {
    return request<CodewatchStatus>('/api/modules/codewatch/status');
  },
  codewatchStart(sources: string[] = ['cursor']) {
    return request<CodewatchStatus>('/api/modules/codewatch/watch/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sources }),
    });
  },
  codewatchSources(sources: string[]) {
    return request<CodewatchStatus>('/api/modules/codewatch/watch/sources', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sources }),
    });
  },
  codewatchStop() {
    return request<CodewatchStatus>('/api/modules/codewatch/watch/stop', { method: 'POST' });
  },
  codewatchInstallHooks() {
    return request<CodewatchHooks>('/api/modules/codewatch/hooks/install', { method: 'POST' });
  },
  codewatchUninstallHooks() {
    return request<CodewatchHooks>('/api/modules/codewatch/hooks/uninstall', { method: 'POST' });
  },

  /** 流式对话：SSE 事件逐个回调；morphs 为当前模型可用的表情形态键（供 LLM 使用） */
  async streamChat(characterId: number, text: string,
                   onEvent: (ev: ChatEvent) => void, signal?: AbortSignal,
                   morphs: string[] = [],
                   mode: 'user' | 'life' | 'continue' | 'proactive' | 'goodbye' | 'welcome' | 'codewatch' | 'touch' | 'along' = 'user',
                   extra: ChatExtra = {},
                   live2d: Record<string, unknown> = {}) {
    const { lifeChatContext } = await import('../features/life/stageLife');
    const body = {
      character_id: characterId, text, morphs, live2d, mode,
      channel: extra.channel || 'personal',
      viewer_id: extra.viewer_id || '',
      viewer_name: extra.viewer_name || '',
      live_session_id: extra.live_session_id || '',
      life_context: lifeChatContext(characterId, mode === 'life'),
      latency_id: extra.latency_id || '',
      scene_id: extra.scene_id || '',
      scene_text: extra.scene_text || '',
      scene_title: extra.scene_title || '',
      scene_conflict: extra.scene_conflict || '',
      scene_opening: extra.scene_opening || '',
      scene_cam: extra.scene_cam || '',
      scene_intent: extra.scene_intent || '',
      scene_background: extra.scene_background || '',
      scene_avoid: extra.scene_avoid || '',
      scene_salt: extra.scene_salt || '',
      scene_resume: extra.scene_resume || '',
      variation: extra.variation || '',
      reroll: !!extra.reroll,
      codewatch_phase: extra.codewatch_phase || '',
      codewatch_title: extra.codewatch_title || '',
      codewatch_tools: extra.codewatch_tools || '',
      codewatch_project: extra.codewatch_project || '',
      codewatch_source: extra.codewatch_source || '',
    };
    const resp = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal,
    });
    if (!resp.ok || !resp.body) throw new Error(`chat ${resp.status}`);
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      let idx: number;
      while ((idx = buf.indexOf('\n\n')) !== -1) {
        const chunk = buf.slice(0, idx);
        buf = buf.slice(idx + 2);
        const line = chunk.split('\n').find((l) => l.startsWith('data:'));
        if (!line) continue;
        try {
          onEvent(JSON.parse(line.slice(5).trim()) as ChatEvent);
        } catch { /* 忽略坏帧 */ }
      }
    }
  },

  async ttsResponse(
    text: string, voice?: string, engine?: string, signal?: AbortSignal,
    qwenSize?: string, qwenStyle?: string, instruct?: string,
  ): Promise<Response> {
    const url = speechTtsUrl();
    const resp = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text, voice: voice ?? '', engine: engine ?? '',
        qwen_size: qwenSize ?? '', qwen_style: qwenStyle ?? '', instruct: instruct ?? '',
      }),
      signal,
    });
    if (!resp.ok) {
      let detail = `tts ${resp.status}`;
      try {
        const body = await resp.json();
        detail = body.detail ?? detail;
      } catch { /* */ }
      throw new Error(detail);
    }
    return resp;
  },

  /** TTS：缓冲完整音频为 Blob。engine 覆盖后端已保存的设置 */
  async tts(text: string, voice?: string, engine?: string, signal?: AbortSignal): Promise<Blob> {
    const resp = await this.ttsResponse(text, voice, engine, signal);
    const buf = await resp.arrayBuffer();
    const type = resp.headers.get('Content-Type') || 'audio/wav';
    return new Blob([buf], { type });
  },

  coinHeartbeat() {
    return request<CoinState>('/api/coins/heartbeat', { method: 'POST' });
  },

  coinBalance() {
    return request<{ balance_milli: number }>('/api/coins/balance');
  },

  coinPreview(sec: number) {
    return request<CoinPreview>(`/api/coins/preview?sec=${Math.max(0, Math.round(sec))}`);
  },

  coinPay(to: string, amountMilli: number) {
    return request<CoinPayResult>('/api/coins/pay', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ to, amount_milli: amountMilli }),
    });
  },

  coinRedeem(note: string) {
    return request<CoinRedeemResult>('/api/coins/redeem', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ note }),
    });
  },

  coinWish(characterId = 0) {
    return request<CoinState & {
      drop_milli: number;
      throws?: { id: string; k: number; gag: boolean }[];
      line?: string;
      wish_times?: number;
    }>('/api/coins/wish', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ character_id: characterId }),
    });
  },

  harnessRelease() {
    return request<{ installed: boolean; running: boolean; home: string }>('/api/modules/harness/release', {
      method: 'POST',
    });
  },

  async stt(wav: Blob): Promise<{ text: string }> {
    const form = new FormData();
    form.append('file', wav, 'speech.wav');
    return request<{ text: string }>('/api/speech/stt', { method: 'POST', body: form });
  },
};
