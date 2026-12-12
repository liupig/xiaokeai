import { api, type AssetItem, type AutonomyStageContext, type AutonomyStageOutcome } from '../../api/client';
import { stage } from '../../engine/stage';
import { isMotionRejected } from '../assets/motionMeta';

async function report(characterId: number, id: string, outcome: AutonomyStageOutcome) {
  for (const delay of [0, 1000, 3000]) {
    if (delay) await new Promise(resolve => window.setTimeout(resolve, delay));
    try {
      await api.finishAutonomyStage(characterId, id, outcome, AbortSignal.timeout(4000));
      return;
    } catch {
      // Repeating the same result cannot change a terminal outcome.
    }
  }
  console.warn('Autonomy stage result could not be acknowledged', id);
}

export function bindAutonomyStage(options: {
  characterId: () => number;
  mayPlay: () => boolean;
  supportsVmd?: () => boolean;
  dialogueBusy: () => boolean;
  stageReserved: () => boolean;
  motions: () => AssetItem[];
}) {
  let lastInput = performance.now();
  let disposed = false;
  let checking = false;
  let playback: { controller: AbortController; characterId: number } | undefined;
  const contextSource = crypto.randomUUID();
  let sequence = 0;
  let context: { id: number; kind: AutonomyStageContext; signature: string; sentAt: number } | undefined;
  let registry: { id: number; paths: string[] } | undefined;

  const interrupt = () => playback?.controller.abort();
  function onInput() {
    lastInput = performance.now();
    interrupt();
  }
  const contextAllowsPlayback = (id: number) => !disposed && id === options.characterId()
    && document.visibilityState === 'visible' && options.mayPlay()
    && performance.now() - lastInput >= 10_000;
  const stageIsIdle = () => stage.director.state === 'idle' && !stage.motion.active
    && !stage.motion.suspended && !!stage.currentAvatar && !stage.currentAvatar.actionActive && !stage.danceLive
    && !stage.reviewOwnsCamera;

  function syncContext() {
    const id = disposed || document.visibilityState !== 'visible' ? 0 : options.characterId();
    const occupied = options.stageReserved() || (!playback && (
      stage.motion.active || stage.motion.suspended || stage.currentAvatar?.actionActive
      || stage.danceLive || stage.reviewOwnsCamera));
    const kind: AutonomyStageContext = options.dialogueBusy() ? 'dialogue'
      : occupied ? 'stage' : 'idle';
    let paths: string[] | undefined;
    if (id && registry?.id === id) {
      const assets = options.supportsVmd?.() === false ? [] : options.motions();
      paths = registry.paths.filter(path => assets.some(item =>
        item.fmt === 'vmd' && item.path.replaceAll('\\', '/') === path && !isMotionRejected(item),
      ));
    }
    if (context && (context.id !== id || (kind === 'idle' && paths === undefined))) {
      void api.setAutonomyStageContext(context.id, contextSource, ++sequence, 'idle').catch(() => {});
      context = undefined;
    }
    if (!id || (kind === 'idle' && paths === undefined)) return;
    const now = performance.now();
    const signature = paths?.join('\n') ?? '';
    if (context?.kind === kind && context.signature === signature && now - context.sentAt < 12000) return;
    context = { id, kind, signature, sentAt: now };
    void api.setAutonomyStageContext(id, contextSource, ++sequence, kind, paths).catch(() => {});
  }

  async function check() {
    if (checking || disposed) return;
    syncContext();
    const characterId = options.characterId();
    if (!playback && (!characterId || !contextAllowsPlayback(characterId) || !stageIsIdle())) return;
    checking = true;
    try {
      if (playback) {
        const current = playback;
        const state = await api.characterAutonomy(current.characterId, AbortSignal.timeout(3500));
        if (!state.stage_active) current.controller.abort();
        return;
      }
      const state = await api.characterAutonomy(characterId, AbortSignal.timeout(3500));
      if (!disposed && characterId === options.characterId()) {
        registry = state.stage_allowed ? { id: characterId, paths: state.stage_action_paths } : undefined;
        syncContext();
      }
      const candidate = state.stage_candidate;
      if (candidate?.capability !== 'vmd' || !contextAllowsPlayback(characterId) || !stageIsIdle()) return;
      const asset = options.motions().find(item => item.fmt === 'vmd'
        && item.path.replaceAll('\\', '/') === candidate.asset_path && !isMotionRejected(item));
      if (!asset) return;
      const requestedAt = performance.now();
      const { action } = await api.claimAutonomyStage(characterId, candidate.activity, AbortSignal.timeout(3500));
      if (!action) return;
      const remaining = action.lease_seconds * 1000 - (performance.now() - requestedAt);
      if (remaining <= 0 || !contextAllowsPlayback(characterId) || !stageIsIdle()) {
        void report(characterId, action.id, 'interrupted');
        return;
      }
      const controller = new AbortController();
      playback = { controller, characterId };
      const timeout = window.setTimeout(() => controller.abort(), remaining);
      let settled = false;
      const finish = (outcome: AutonomyStageOutcome) => {
        if (settled) return;
        settled = true;
        window.clearTimeout(timeout);
        if (playback?.controller === controller) playback = undefined;
        void report(characterId, action.id, outcome);
      };
      void stage.playMotion(api.assetUrl(asset), { once: true, signal: controller.signal, onOutcome: finish })
        .then(ok => {
          if (!ok) finish(controller.signal.aborted ? 'interrupted' : 'failed');
        })
        .catch(() => {
          finish('failed');
          controller.abort();
        });
    } catch {
      // A claim without an acknowledgement expires without being replayed.
    } finally {
      checking = false;
    }
  }

  const onVisibility = () => {
    if (document.visibilityState !== 'visible') onInput();
    syncContext();
  };
  const timer = window.setInterval(check, 4000);
  window.addEventListener('pointerdown', onInput, true);
  window.addEventListener('keydown', onInput, true);
  window.addEventListener('pagehide', onInput);
  document.addEventListener('visibilitychange', onVisibility);
  return {
    interrupt,
    syncContext,
    stop() {
      disposed = true;
      syncContext();
      interrupt();
      window.clearInterval(timer);
      window.removeEventListener('pointerdown', onInput, true);
      window.removeEventListener('keydown', onInput, true);
      window.removeEventListener('pagehide', onInput);
      document.removeEventListener('visibilitychange', onVisibility);
    },
  };
}
