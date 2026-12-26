<script setup lang="ts">
import StagePanel from './StagePanel.vue';
import { computed, ref, watch } from 'vue';
import { NButton, NInput, NSelect, NTabPane, NTabs } from 'naive-ui';
import { CAM_SHOTS } from '../../engine/camera';
import { isAdvancedShot } from '../../engine/shotRules';
import { stage, type StandSlot } from '../../engine/stage';
import type { ActionKey, CamShotId, EmotionKey } from '../../engine/types';
import Live2DPanel from '../live2d/Live2DPanel.vue';
import { applyEmotion, parseEmotionMap } from '../performance/emotionMap';
import { isFramingCam } from '../performance/camLexicon';
import { repertoire } from '../performance/repertoire';
import { useAssetsStore } from '../../stores/assets';
import { useCharacterStore } from '../../stores/character';
import {
  MOTION_CATS, isMotionRejected, legacyMotion, motionCameraUrl, motionHint, motionReviewStatus, motionSearchText,
  originalCollections, originalMotion, parseMotionCat, playAssetMotion, refinedDance, stripCatPrefix, type MotionCat,
} from '../assets/motionMeta';
import { api } from '../../api/client';
import { motionTitle, t } from '../../i18n';
import { useSettingsStore } from '../../stores/settings';

defineProps<{ show: boolean }>();
const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>();

const assets = useAssetsStore();
const characters = useCharacterStore();
const settings = useSettingsStore();

const sizeShots = computed(() => CAM_SHOTS.filter((c) =>
  ['close', 'bust', 'half', 'threeQ', 'full', 'long'].includes(c.id)));
const moveShots = computed(() => CAM_SHOTS.filter((c) => !isAdvancedShot(c.id) &&
  !['close', 'bust', 'half', 'threeQ', 'full', 'long'].includes(c.id)));
const libraryCams = computed(() => assets.cameras.filter((c) => !isFramingCam(c)));
const currentShot = ref<CamShotId>('full');
const currentCamera = ref('');
const emotions = computed(() => {
  settings.locale.ui;
  return (['neutral', 'happy', 'angry', 'sad', 'relaxed'] as EmotionKey[])
    .map((key) => ({ key, label: t(`emo.${key}`) }));
});
const actions = computed(() => {
  settings.locale.ui;
  return (['nod', 'shake'] as ActionKey[]).map((key) => ({ key, label: t(`act.${key}`) }));
});
const stands = computed(() => {
  settings.locale.ui;
  return (['left', 'center', 'right'] as StandSlot[]).map((key) => ({ key, label: t(`stand.${key}`) }));
});

const currentEmotion = ref<EmotionKey>('neutral');
const standSlot = ref<StandSlot>(stage.standSlot);
const morphSearch = ref('');
const motionSearch = ref('');
const motionCat = ref<MotionCat | 'original' | 'legacy' | 'refined'>('idle');
const motionGroup = ref('');
const usage = ref<'chat' | 'idle' | ''>('');
function showOriginals(mode: typeof usage.value = '') {
  motionCat.value = 'original';
  usage.value = mode;
  motionGroup.value = '';
  motionSearch.value = '';
}
watch(motionCat, (next, prev) => {
  if ((prev === 'original' || prev === 'refined') && next !== prev && /^#\d+$/.test(motionSearch.value)) motionSearch.value = '';
});
const activeMorphs = ref(new Set<string>());
const currentMotion = ref('');

const morphNames = computed(() => characters.modelInfo?.morphNames ?? []);
const filteredMorphs = computed(() =>
  morphSearch.value
    ? morphNames.value.filter((n) => n.includes(morphSearch.value.trim()))
    : morphNames.value
);
const supportsMotions = computed(() => characters.modelInfo?.supportsVmd ?? false);
const isLive2D = computed(() => characters.modelInfo?.format === 'live2d');
const activeTab = ref('morphs');
watch([isLive2D, supportsMotions], ([live2d, motions]) => {
  activeTab.value = live2d ? 'live2d' : motions ? 'motions' : 'morphs';
}, { immediate: true });

const originals = computed(() => assets.motions.filter(m => originalMotion(m))
  .sort((a, b) => originalMotion(a)!.id - originalMotion(b)!.id));
const legacy = computed(() => assets.motions.filter(m => legacyMotion(m))
  .sort((a, b) => legacyMotion(a)!.index - legacyMotion(b)!.index));
const refined = computed(() => assets.motions.filter(m => refinedDance(m))
  .sort((a, b) => refinedDance(a)!.id - refinedDance(b)!.id));
const originalGroups = computed(() => (['chat', 'idle'] as const).map(key => ({
  key, label: t(key === 'chat' ? 'quick.chatMotions' : 'quick.idleMotions'),
  rows: originals.value.filter(m => originalMotion(m)?.usage === key),
})));
const packRows = computed(() => motionCat.value === 'original'
  ? originalGroups.value.find(g => g.key === usage.value)?.rows ?? originals.value
  : motionCat.value === 'refined' ? refined.value
  : motionCat.value === 'legacy' ? legacy.value : null);
const groupOf = (m: { path: string }) => (originalMotion(m) ?? legacyMotion(m) ?? refinedDance(m))?.group;
const groupOptions = computed(() => {
  const counts = new Map<string, number>();
  if (motionCat.value === 'original') {
    for (const [name, ids] of originalCollections) {
      const count = packRows.value?.filter(m => ids.has(originalMotion(m)!.id)).length;
      if (count) counts.set(name, count);
    }
  }
  for (const m of packRows.value ?? []) {
    const key = groupOf(m);
    if (key) counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return [{ label: t('quick.allGroups'), value: '' },
    ...Array.from(counts, ([value, count]) => ({ label: value + ' · ' + count, value }))];
});
watch(groupOptions, options => {
  if (!options.some(o => o.value === motionGroup.value)) motionGroup.value = '';
});
watch(legacy, list => {
  if (!list.length && motionCat.value === 'legacy') motionCat.value = 'idle';
});
watch(originals, list => {
  if (!list.length && motionCat.value === 'original') motionCat.value = 'idle';
});
watch(refined, list => {
  if (!list.length && motionCat.value === 'refined') motionCat.value = 'dance';
});

const groupedMotions = computed(() => {
  const q = motionSearch.value.trim().toLowerCase();
  return (packRows.value ?? assets.motions).filter((m) => {
    if (!packRows.value && parseMotionCat(m) !== motionCat.value) return false;
    if (packRows.value && motionGroup.value) {
      const collection = motionCat.value === 'original' && originalCollections.get(motionGroup.value);
      if (collection ? !collection.has(originalMotion(m)!.id) : groupOf(m) !== motionGroup.value) return false;
    }
    if (motionCat.value === 'original' && /^#\d+$/.test(q)) return originalMotion(m)?.id === Number(q.slice(1));
    if (motionCat.value === 'refined' && /^#\d+$/.test(q)) return refinedDance(m)?.id === Number(q.slice(1));
    return !q || motionSearchText(m).includes(q);
  });
});

function findOriginal(id: number | null | undefined) {
  if (!id) return;
  showOriginals();
  motionSearch.value = '#' + id;
}

const catCounts = computed(() => {
  const c: Record<MotionCat, number> = { idle: 0, greet: 0, interact: 0, dance: 0 };
  for (const m of assets.motions) c[parseMotionCat(m)] += 1;
  return c;
});
const motionIndex = computed(() => groupedMotions.value.findIndex((m) => m.name === currentMotion.value));
const reviewPosition = computed(() => `${motionIndex.value < 0 ? 0 : motionIndex.value + 1} / ${groupedMotions.value.length}`);

async function playMotionOffset(offset: number) {
  const list = groupedMotions.value;
  if (!list.length) return;
  const current = motionIndex.value;
  const index = current < 0 ? (offset > 0 ? 0 : list.length - 1) : current + offset;
  if (index < 0 || index >= list.length) return;
  await playMotion(list[index].name);
}

function setCam(id: CamShotId) {
  currentShot.value = id;
  currentCamera.value = '';
  stage.playShot(id);
}

function goStand(slot: StandSlot) {
  standSlot.value = slot;
  stage.goToStand(slot);
}

async function playCamera(name: string) {
  const cam = assets.cameras.find((c) => c.name === name);
  if (!cam) return;
  currentCamera.value = name;
  await stage.playCameraVmd(api.assetUrl(cam));
}

function stopCamera() {
  currentCamera.value = '';
  stage.stopCamera();
}

function setEmotion(e: EmotionKey) {
  currentEmotion.value = e;
  applyEmotion(e, parseEmotionMap(characters.current?.emotion_map ?? '{}'));
}

function toggleMorph(name: string) {
  const on = !activeMorphs.value.has(name);
  if (on) activeMorphs.value.add(name);
  else activeMorphs.value.delete(name);
  activeMorphs.value = new Set(activeMorphs.value);
  stage.setMorph(name, on);
}

function resetMorphs() {
  activeMorphs.value = new Set();
  stage.resetMorphs();
}

function togglePart(part: { label: string; visible: boolean }) {
  if (stage.setPartVisible(part.label, !part.visible)) part.visible = !part.visible;
}

async function playMotion(name: string) {
  const motion = assets.motionByName(name);
  if (!motion || isMotionRejected(motion)) return;
  currentMotion.value = name;
  if (refinedDance(motion) && !currentCamera.value && !motionCameraUrl(motion)) {
    const size = repertoire.frameDancePreview(name, next => {
      if (currentMotion.value === name) currentShot.value = next;
    });
    if (size) currentShot.value = size;
  }
  await playAssetMotion(motion);
}

function stopMotion() {
  currentMotion.value = '';
  stage.stopMotion();
}

async function setReview(m: { id: number; name: string }, status: 'pending' | 'approved' | 'rejected') {
  await assets.setMotionReviewStatus(m.id, status);
  if (status === 'rejected' && currentMotion.value === m.name) stopMotion();
}

async function removeMotion(m: { id: number; name: string; label: string }) {
  if (!window.confirm(`确定删除动作“${m.label}”及其文件吗？此操作不可撤销。`)) return;
  if (currentMotion.value === m.name) stopMotion();
  await assets.remove(m.id, true);
}
</script>

<template>
  <StagePanel :show="show" :title="t('stageShell.controls')" size="small"
              @update:show="emit('update:show', $event)">
      <div class="rows">
        <div v-if="characters.modelInfo?.fittingParts?.length" class="row">
          <span class="row-label">部件显示</span>
          <div class="control-grid">
            <n-button v-for="part in characters.modelInfo.fittingParts" :key="part.label"
                      size="small" :type="part.visible ? 'primary' : 'default'"
                      :aria-pressed="part.visible" @click="togglePart(part)">{{ part.label }}</n-button>
          </div>
        </div>
        <div v-if="!isLive2D" class="row camera">
          <span class="row-label">{{ t('quick.shot') }}</span>
          <div class="control-grid">
            <n-button v-for="c in sizeShots" :key="c.id" size="small" quaternary
                      :type="currentShot === c.id && !currentCamera ? 'primary' : 'default'"
                      @click="setCam(c.id)">{{ t('cam.' + c.id) }}</n-button>
          </div>
        </div>
        <div v-if="!isLive2D" class="row camera">
          <span class="row-label">{{ t('quick.move') }}</span>
          <div class="control-grid">
            <n-button v-for="c in moveShots" :key="c.id" size="small" quaternary
                      :type="currentShot === c.id && !currentCamera ? 'primary' : 'default'"
                      @click="setCam(c.id)">{{ t('cam.' + c.id) }}</n-button>
          </div>
        </div>
        <div class="row expression">
          <span class="row-label">{{ t('quick.face') }}</span>
          <div class="control-grid">
            <n-button v-for="e in emotions" :key="e.key" size="small"
                      :type="currentEmotion === e.key ? 'primary' : 'default'"
                      :quaternary="currentEmotion !== e.key"
                      @click="setEmotion(e.key)">{{ e.label }}</n-button>
          </div>
        </div>
        <div v-if="!isLive2D" class="row position">
          <span class="row-label">{{ t('quick.stand') }}</span>
          <div class="control-grid">
            <n-button v-for="s in stands" :key="s.key" size="small"
                      :type="standSlot === s.key ? 'primary' : 'default'"
                      :quaternary="standSlot !== s.key"
                      @click="goStand(s.key)">{{ s.label }}</n-button>
          </div>
        </div>
        <div class="row action">
          <span class="row-label">{{ t('quick.act') }}</span>
          <div class="control-grid">
            <n-button v-for="a in actions" :key="a.key" size="small" quaternary
                      @click="stage.triggerAction(a.key)">{{ a.label }}</n-button>
          </div>
        </div>
      </div>

      <n-tabs v-model:value="activeTab" type="line" size="small">
        <n-tab-pane v-if="isLive2D" name="live2d" tab="Live2D">
          <Live2DPanel />
        </n-tab-pane>
        <n-tab-pane v-if="supportsMotions" name="motions" :tab="t('quick.motions')">
          <div class="cat-row">
            <n-button v-for="c in MOTION_CATS" :key="c.key" size="tiny"
                      :type="motionCat === c.key ? 'primary' : 'default'"
                      :quaternary="motionCat !== c.key"
                      @click="motionCat = c.key">
              {{ t('cat.' + c.key) }} {{ catCounts[c.key] }}
            </n-button>
          </div>
          <div v-if="originals.length || legacy.length || refined.length" class="morph-tools">
            <n-button v-if="legacy.length" size="small" secondary
                      :type="motionCat === 'legacy' ? 'primary' : 'default'"
                      :aria-pressed="motionCat === 'legacy'" @click="motionCat = 'legacy'">
              {{ t('quick.legacyMotions') }} {{ legacy.length }}
            </n-button>
            <n-button v-if="originals.length" size="small" secondary
                      :type="motionCat === 'original' ? 'primary' : 'default'"
                      :aria-pressed="motionCat === 'original'" @click="showOriginals()">
              {{ t('quick.originalMotions') }} {{ originals.length }}
            </n-button>
            <n-select v-if="packRows" v-model:value="motionGroup" size="small"
                      :options="groupOptions" :consistent-menu-width="false" />
          </div>
          <div v-if="originals.length || refined.length" class="cat-row original-usage">
            <n-button v-for="g in originalGroups" :key="g.key" size="small" secondary
                      :aria-pressed="motionCat === 'original' && usage === g.key"
                      :type="motionCat === 'original' && usage === g.key ? 'primary' : 'default'"
                      @click="showOriginals(g.key)">
              {{ g.label }} {{ g.rows.length }}
            </n-button>
            <n-button v-if="refined.length" size="small" secondary
                      :aria-pressed="motionCat === 'refined'"
                      :type="motionCat === 'refined' ? 'primary' : 'default'"
                      @click="motionCat = 'refined'; motionGroup = ''; motionSearch = ''">
              {{ t('quick.refinedDances') }} {{ refined.length }}
            </n-button>
          </div>
          <div class="morph-tools">
            <n-input v-model:value="motionSearch" size="small" :placeholder="t('quick.searchMotion')" clearable />
            <n-button size="small" type="warning" secondary @click="stopMotion">{{ t('quick.stop') }}</n-button>
          </div>
          <div v-if="groupedMotions.length" class="review-nav">
            <n-button size="tiny" :disabled="motionIndex <= 0" @click="playMotionOffset(-1)" :aria-label="t('quick.previous')">‹</n-button>
            <span>{{ reviewPosition }}</span>
            <n-button size="tiny" :disabled="motionIndex >= groupedMotions.length - 1" @click="playMotionOffset(1)" :aria-label="t('quick.next')">›</n-button>
          </div>
          <div v-if="!groupedMotions.length" class="empty">{{ t('quick.emptyMotion') }}</div>
          <div v-else class="motion-list">
            <div v-for="m in groupedMotions" :key="m.id" class="motion-item" :class="{ rejected: isMotionRejected(m) }">
              <n-button class="motion-name" size="small" :title="motionHint(m)" :disabled="isMotionRejected(m)"
                        :type="currentMotion === m.name ? 'primary' : 'default'"
                        :quaternary="currentMotion !== m.name"
                        @click="playMotion(m.name)">{{ settings.locale.reply === 'zh-CN' ? stripCatPrefix(m.label) : motionTitle(m.name, m.label) }}</n-button>
              <div class="motion-actions">
                <n-button v-if="motionCat === 'legacy' && legacyMotion(m)?.original && originals.length"
                          size="tiny" secondary @click="findOriginal(legacyMotion(m)?.original)">
                  → #{{ legacyMotion(m)?.original }}
                </n-button>
                <n-button size="tiny" quaternary :type="motionReviewStatus(m) === 'approved' ? 'success' : 'default'"
                          @click="setReview(m, 'approved')">可用</n-button>
                <n-button size="tiny" quaternary :type="isMotionRejected(m) ? 'error' : 'default'"
                          @click="setReview(m, 'rejected')">不可用</n-button>
                <n-button v-if="isMotionRejected(m)" size="tiny" quaternary type="warning"
                          @click="removeMotion(m)">删除</n-button>
              </div>
            </div>
          </div>
        </n-tab-pane>
        <n-tab-pane name="cameras" :tab="t('quick.cameras')" :disabled="isLive2D">
          <div class="morph-tools">
            <span class="hint-inline">VMD</span>
            <n-button size="small" type="warning" secondary @click="stopCamera">复位</n-button>
          </div>
          <div v-if="!libraryCams.length" class="empty">{{ t('quick.emptyCam') }}</div>
          <div v-else class="grid">
            <n-button v-for="c in libraryCams" :key="c.id" :title="c.label" size="small"
                      :type="currentCamera === c.name ? 'primary' : 'default'"
                      :quaternary="currentCamera !== c.name"
                      @click="playCamera(c.name)">{{ stripCatPrefix(c.label) }}</n-button>
          </div>
        </n-tab-pane>
        <n-tab-pane name="morphs" :tab="t('quick.morphs')">
          <div class="morph-tools">
            <n-input v-model:value="morphSearch" size="small" :placeholder="t('quick.searchMorph')" clearable />
            <n-button size="small" quaternary @click="resetMorphs">{{ t('quick.reset') }}</n-button>
          </div>
          <div class="grid morphs">
            <n-button v-for="name in filteredMorphs" :key="name" :title="name" size="tiny"
                      :type="activeMorphs.has(name) ? 'primary' : 'default'"
                      :quaternary="!activeMorphs.has(name)"
                      @click="toggleMorph(name)">{{ name }}</n-button>
          </div>
        </n-tab-pane>
      </n-tabs>
  </StagePanel>
</template>

<style scoped>
.rows {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 16px;
}

.row {
  --control-accent: #bedcf1;
  --control-tint: #81b7d514;
  display: grid;
  gap: 7px;
  padding: 9px;
  border: 1px solid var(--panel-line);
  border-radius: 11px;
  background: var(--control-tint);
}
.row.expression { --control-accent: #eec3d6; --control-tint: #d18eac16; }
.row.position { --control-accent: #b7ded2; --control-tint: #72b6a310; }
.row.action { --control-accent: #f0d3ad; --control-tint: #d4a36e12; }
.row-label {
  padding-inline: 2px;
  color: var(--control-accent);
  font-size: 12px;
  font-weight: 600;
}
.control-grid, .grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 5px;
}
.row.action .control-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.grid, .motion-list { padding-top: 8px; }
.control-grid :deep(.n-button), .grid :deep(.n-button), .cat-row :deep(.n-button) {
  min-width: 0;
  padding-inline: 5px;
}
.control-grid :deep(.n-button) { background: #241f2e80; }
.control-grid :deep(.n-button--primary-type) {
  background: var(--control-accent);
  color: #292131;
}
.control-grid :deep(.n-button__content), .grid :deep(.n-button__content),
.cat-row :deep(.n-button__content), .motion-name :deep(.n-button__content) {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
}
.motion-list { display: grid; gap: 5px; }
.motion-item {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border-radius: 8px;
  background: var(--panel-card);
}
.motion-name { min-width: 0; justify-content: flex-start; }
.motion-name.n-button--primary-type { background: var(--panel-accent); color: #292131; }
.motion-actions { display: flex; align-items: center; }
.motion-actions :deep(.n-button) { padding-inline: 4px; }

.motion-item.rejected {
  background: rgba(255, 100, 100, 0.1);
}

.motion-item.rejected > :first-child {
  opacity: 0.5;
  text-decoration: line-through;
}

.morph-tools {
  display: flex;
  gap: 6px;
  padding-top: 8px;
}

.review-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 8px;
  font-size: 12px;
  opacity: 0.8;
}

.cat-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 4px;
  padding-top: 8px;
}
.original-usage { grid-template-columns: repeat(auto-fit, minmax(86px, 1fr)); }

.hint-inline {
  font-size: 11px;
  opacity: 0.55;
  flex: 1;
}

.empty {
  padding: 20px 6px;
  font-size: 13px;
  opacity: 0.55;
}

</style>
