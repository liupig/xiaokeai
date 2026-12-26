<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { NSwitch } from 'naive-ui';
import { api, type AutonomyPolicy, type CharacterAutonomy, type CharacterLifeJournal, type JourneyThread } from '../../api/client';
import { t } from '../../i18n';
import { useCharacterStore } from '../../stores/character';
import LifeEvolution from './LifeEvolution.vue';
import PersonalLife from './PersonalLife.vue';
import CreativeGoals from './CreativeGoals.vue';

import { useChatStore } from '../../stores/chat';
import { useSettingsStore } from '../../stores/settings';

const emit = defineEmits<{ (e: 'chat'): void }>();
const props = defineProps<{ show: boolean }>();
const characters = useCharacterStore();
const journal = ref<CharacterLifeJournal | null>(null);
const status = ref<'loading' | 'disabled' | 'ready' | 'error'>('loading');
const savingId = ref<number>();
const saveErrorId = ref<number>();
const reload = ref(0);
const agendaPeriods = ['today', 'week', 'month'] as const;
const sections = ['journal_plan', 'journal_month'] as const;
const settings = useSettingsStore();
const followed = ref<JourneyThread[]>([]);
const interactionError = ref('');
const interacting = ref(false);
const canFollow = computed(() => settings.modules.journey !== false);
const mood = ref('');
const personalValue = ref('');
const moodStatus = ref<'loading' | 'ready' | 'error'>('ready');
watch(() => [props.show, characters.currentId, canFollow.value] as const,
  async ([visible, id, enabled], _, cleanup) => {
    mood.value = '';
    personalValue.value = '';
    moodStatus.value = 'ready';
    if (!visible || !id || !enabled) return;
    moodStatus.value = 'loading';
    let stale = false;
    cleanup(() => { stale = true; });
    const state = await api.journeyState(id).catch(() => null);
    if (stale || characters.currentId !== id) return;
    mood.value = state?.autonomy?.current_mood?.trim() ?? '';
    personalValue.value = state?.autonomy?.personal_value?.trim() ?? '';
    moodStatus.value = state ? 'ready' : 'error';
  }, { immediate: true, flush: 'sync' });
const followingPlan = computed(() => followed.value.some(thread => thread.text === journal.value?.journal_plan));
const autonomy = ref<CharacterAutonomy>();
const currentGoal = computed(() => autonomy.value?.creative?.goal);
const nextMilestone = computed(() => currentGoal.value?.milestones.find(step => !step.evidence));
const completedMilestones = computed(() => currentGoal.value?.milestones.filter(step => step.evidence).length ?? 0);
const drafts = computed(() => {
  const workspace = autonomy.value?.creative;
  return [...(workspace?.draft ? [workspace.draft] : []), ...(workspace?.other_drafts ?? [])];
});
const journalTabs = ['life', 'goals', 'memory', 'permissions'] as const;
const journalTab = ref<(typeof journalTabs)[number]>('life');
const avatarFailed = ref(false);
watch(() => [characters.currentId, characters.current?.avatar_path], () => {
  journalTab.value = 'life';
  avatarFailed.value = false;
});
const autonomyError = ref(false);
const savingAutonomy = ref(false);
const autonomyRevision = ref(0);
const policyDraft = ref<AutonomyPolicy>();
const policySaved = ref(false);
const policyConflict = computed(() => policyDraft.value?.quiet_start === policyDraft.value?.quiet_end);
const hours = Array.from({ length: 24 }, (_, hour) => hour);
let autonomyWrite = 0;

watch(() => characters.currentId, () => {
  policyDraft.value = undefined;
  policySaved.value = false;
});

async function savePolicy() {
  const id = characters.currentId;
  if (!id || !policyDraft.value || policyConflict.value || savingAutonomy.value) return;
  savingAutonomy.value = true;
  autonomyWrite++;
  autonomyError.value = false;
  policySaved.value = false;
  try {
    const result = await api.setCharacterAutonomyPolicy(id, policyDraft.value);
    if (characters.currentId === id) {
      autonomy.value = result;
      policyDraft.value = undefined;
      policySaved.value = true;
    }
  } catch {
    if (characters.currentId === id) autonomyError.value = true;
  } finally {
    autonomyWrite++;
    savingAutonomy.value = false;
    if (characters.currentId !== id) autonomyRevision.value++;
  }
}

function updateEvolution(state: CharacterAutonomy) {
  autonomyWrite++;
  autonomy.value = state;
}

watch(() => [props.show, characters.currentId, autonomyRevision.value] as const,
  ([visible, id], previous, cleanup) => {
    if (id !== previous?.[1]) {
      autonomy.value = undefined;
      autonomyError.value = false;
    }
    if (!visible || !id) return;
    const controller = new AbortController();
    let requestNumber = 0;
    async function refresh() {
      const request = ++requestNumber;
      const revision = autonomyWrite;
      try {
        const result = await api.characterAutonomy(id!, controller.signal);
        if (controller.signal.aborted || request !== requestNumber || savingAutonomy.value || revision !== autonomyWrite) return;
        autonomy.value = result;
        autonomyError.value = false;
      } catch {
        if (!controller.signal.aborted && request === requestNumber
            && !savingAutonomy.value && revision === autonomyWrite) autonomyError.value = true;
      }
    }
    void refresh();
    const timer = window.setInterval(refresh, 15000);
    cleanup(() => {
      controller.abort();
      window.clearInterval(timer);
    });
  }, { immediate: true });

async function toggleAutonomy(enabled: boolean, setting: 'life' | 'stage' | 'invitation' | 'creative' = 'life') {
  const id = characters.currentId;
  if (!id || savingAutonomy.value) return;
  savingAutonomy.value = true;
  autonomyWrite++;
  autonomyError.value = false;
  try {
    const save = {
      life: api.setCharacterAutonomy, stage: api.setCharacterAutonomyStage,
      invitation: api.setCharacterAutonomyInvitation,
      creative: api.setCharacterCreativeWork,
    }[setting];
    const result = await save(id, enabled);
    if (characters.currentId === id) autonomy.value = result;
  } catch {
    if (characters.currentId === id) autonomyError.value = true;
  } finally {
    autonomyWrite++;
    savingAutonomy.value = false;
    if (characters.currentId !== id) autonomyRevision.value++;
  }
}

watch(
  () => [props.show, characters.currentId, canFollow.value, reload.value] as const,
  async ([visible, id, enabled], _previous, cleanup) => {
    followed.value = [];
    interactionError.value = '';
    if (!visible || !id || !enabled) return;
    const controller = new AbortController();
    cleanup(() => controller.abort());
    try {
      const entries = await api.journalThreads(id, controller.signal);
      if (!controller.signal.aborted) followed.value = entries;
    } catch {
      if (!controller.signal.aborted) interactionError.value = t('char.journal.actionError');
    }
  },
  { immediate: true },
);

async function interact(action: 'follow' | 'remove' | 'ask' | 'try' | 'askProject', text: string) {
  const id = characters.currentId;
  if (!id || interacting.value) return;
  interacting.value = true;
  interactionError.value = '';
  try {
    if (action === 'follow') {
      const entry = await api.followLifeJournal(id, text);
      if (characters.currentId === id) followed.value = [entry, ...followed.value.filter(row => row.id !== entry.id)];
    } else if (action === 'remove') {
      await api.journeyThreadDelete(id, text);
      if (characters.currentId === id) followed.value = followed.value.filter(row => row.id !== text);
    } else {
      const prompt = action === 'askProject' ? text
        : t(action === 'ask' ? 'char.journal.askPrompt' : 'char.journal.tryPrompt', { text });
      const result = await useChatStore().send(prompt);
      if (characters.currentId === id) {
        if (result === 'sent' || result === 'hold') emit('chat');
        else interactionError.value = t('char.journal.actionError');
      }
    }
  } catch {
    if (characters.currentId === id) interactionError.value = t('char.journal.actionError');
  } finally {
    interacting.value = false;
  }
}


watch(
  () => [props.show, characters.currentId, characters.current?.character_life_enabled, reload.value] as const,
  async ([visible, id, enabled], _previous, cleanup) => {
    journal.value = null;
    if (!visible || !id) return;
    status.value = enabled ? 'loading' : 'disabled';
    if (!enabled) return;
    const controller = new AbortController();
    cleanup(() => controller.abort());
    try {
      const result = await api.characterLifeJournal(id, controller.signal);
      if (controller.signal.aborted) return;
      journal.value = result.journal;
      status.value = result.enabled ? 'ready' : 'disabled';
    } catch {
      if (!controller.signal.aborted) status.value = 'error';
    }
  },
  { immediate: true },
);

async function toggle(enabled: boolean) {
  const id = characters.currentId;
  if (!id || savingId.value) return;
  savingId.value = id;
  saveErrorId.value = undefined;
  try {
    const result = await api.setCharacterLifeEnabled(id, enabled);
    const character = characters.list.find((item) => item.id === id);
    if (character) character.character_life_enabled = result.enabled;
  } catch {
    saveErrorId.value = id;
  } finally {
    savingId.value = undefined;
  }
}
</script>

<template>
  <section v-if="characters.current" class="journal">
    <header class="profile-header">
      <div class="profile-portrait">
        <img v-if="characters.current.avatar_path && !avatarFailed" :src="api.characterAvatarUrl(characters.current.id!)"
             alt="" @error="avatarFailed = true" />
        <span v-else aria-hidden="true">{{ Array.from(characters.current.name.trim())[0] || '·' }}</span>
      </div>
      <div class="profile-identity">
        <p>{{ t('char.journal.title') }}</p>
        <h2>{{ characters.current.name }}</h2>
        <span v-if="autonomy" class="profile-status" :class="{ 'profile-status-active': autonomy.enabled }">
          {{ t(autonomy.enabled ? 'char.profile.active' : 'char.profile.paused') }}
        </span>
      </div>
    </header>
    <dl class="profile-vitals">
      <div class="profile-mood">
        <dt>{{ t('char.profile.mood') }}</dt>
        <dd aria-live="polite">
          {{ moodStatus === 'loading' ? t('char.journal.loading')
            : moodStatus === 'error' ? t('char.journal.actionError')
            : mood || t('char.profile.noRecord') }}
        </dd>
      </div>
      <div v-for="metric in (['energy', 'curiosity'] as const)" :key="metric">
        <dt>{{ t('char.profile.' + metric) }}</dt>
        <dd v-if="autonomy?.[metric] != null">
          <span>{{ autonomy[metric] }} / 100</span>
          <meter min="0" max="100" :value="autonomy[metric]" :aria-label="t('char.profile.' + metric)" />
        </dd>
        <dd v-else>{{ t('char.profile.noRecord') }}</dd>
      </div>
      <div v-if="personalValue">
        <dt>{{ t('char.profile.personalValue') }}</dt>
        <dd>{{ personalValue }}</dd>
      </div>
    </dl>
    <nav class="profile-nav" :aria-label="t('char.journal.title')">
      <button v-for="tab in journalTabs" :key="tab" type="button" :aria-pressed="journalTab === tab"
              @click="journalTab = tab">{{ t('char.profile.' + tab) }}</button>
    </nav>

    <p v-if="autonomyError" class="profile-alert" role="alert">{{ t('char.journal.actionError') }}</p>
    <p v-if="interactionError" class="profile-alert" role="alert">{{ interactionError }}</p>
    <div v-show="journalTab === 'life'" class="profile-panel">
      <section class="journal-entry">
        <div class="journal-header">
          <h3>{{ t('char.personal.heading', { name: characters.current.name }) }}</h3>
        </div>
        <div v-if="autonomy && !autonomy.creative_enabled">
          <p>{{ t(autonomy.enabled ? 'char.profile.enableWork' : 'char.profile.enableLife') }}</p>
          <button type="button" @click="journalTab = 'permissions'">{{ t('char.profile.permissions') }}</button>
        </div>
        <p v-else-if="!autonomy && !autonomyError" role="status">{{ t('char.journal.loading') }}</p>
        <p v-if="autonomy?.creative_enabled && autonomy.policy?.daily_model_limit === 0" role="status">
          {{ t('char.policy.budgetPaused') }}
        </p>
        <p v-else-if="autonomy?.creative_enabled && autonomy.creative?.status && autonomy.creative.status !== 'resting'" role="status">
          {{ t('char.creative.' + autonomy.creative.status) }}
        </p>
        <article v-if="currentGoal?.status === 'active'" class="current-project">
          <div class="project-meta">
            <span>{{ t('char.profile.currentProject') }}</span>
            <span>{{ completedMilestones }}/{{ currentGoal.milestones.length }}</span>
          </div>
          <h4>{{ currentGoal.title }}</h4>
          <p>{{ currentGoal.motivation }}</p>
          <div v-if="nextMilestone" class="next-step">
            <strong>{{ t('char.profile.nextStep') }}</strong>
            <span>{{ nextMilestone.title }}</span>
          </div>
          <p v-if="autonomy?.creative?.status === 'resting' && autonomy.creative.next_at && autonomy.enabled
                   && autonomy.creative_enabled && autonomy.policy?.daily_model_limit !== 0">
            {{ t('char.goals.next', { date: new Date(autonomy.creative.next_at * 1000).toLocaleString() }) }}
          </p>
          <button type="button" @click="journalTab = 'goals'">{{ t('char.profile.goals') }}</button>
        </article>
        <section v-if="drafts.length" class="work-shelf">
          <h4>{{ t('char.profile.drafts') }} <span>{{ drafts.length }}</span></h4>
          <details v-for="draft in drafts" :key="draft.id" class="work-card">
            <summary>{{ draft.title }} <small>{{ t('char.creative.revision', { count: draft.revision }) }}</small></summary>
            <p>{{ draft.purpose }}</p>
            <p class="work-content">{{ draft.content }}</p>
          </details>
        </section>
        <p v-else-if="currentGoal?.status === 'active' && !autonomy?.creative?.works?.length" class="work-empty">
          {{ t('char.profile.planOnly') }}
        </p>
        <template v-if="autonomy?.creative?.works?.length">
          <h4 class="work-heading">{{ t('char.personal.works') }} <span>{{ autonomy.creative.works.length }}</span></h4>
          <details v-for="work in autonomy.creative.works" :key="work.id">
            <summary>
              {{ work.title }}
              <time v-if="work.finished_at" class="work-date">{{ new Date(work.finished_at * 1000).toLocaleDateString() }}</time>
            </summary>
            <p style="white-space: pre-wrap">{{ work.content }}</p>
            <p>{{ work.lesson }}</p>
          </details>
        </template>
        <button v-if="autonomy?.creative_enabled && (currentGoal || drafts.length || autonomy.creative?.works?.length)"
                type="button" @click="interact('askProject', t('char.personal.askPrompt'))">{{ t('char.personal.ask') }}</button>
      </section>
      <details v-if="autonomy?.personal_life?.works?.length">
        <summary>{{ t('char.creative.archive') }}</summary>
        <PersonalLife :name="characters.current.name" :life="autonomy.personal_life" :enabled="false" />
      </details>

      <section class="profile-paper">
        <div class="profile-section-heading">
          <h3>{{ t('char.journal.title') }}</h3>
          <n-switch :value="characters.current.character_life_enabled === true"
                    :loading="savingId === characters.currentId" :disabled="savingId !== undefined"
                    :aria-label="t('mod.characterLife')" @update:value="toggle" />
        </div>
        <section v-if="followed.length" class="journal-following">
          <h3>{{ t('char.journal.following') }}</h3>
          <ul>
            <li v-for="thread in followed" :key="thread.id">
              <p>{{ thread.text }}</p>
              <div class="journal-actions">
                <button type="button" :disabled="interacting" @click="interact('ask', thread.text)">{{ t('char.journal.ask') }}</button>
                <button type="button" :disabled="interacting" @click="interact('remove', thread.id)">{{ t('char.journal.unfollow') }}</button>
              </div>
            </li>
          </ul>
        </section>
        <p v-if="saveErrorId === characters.currentId" role="alert">{{ t('char.journal.saveError') }}</p>
        <div v-if="status === 'error'" role="status">
          <p>{{ t('char.journal.error') }}</p>
          <button type="button" @click="reload++">{{ t('char.journal.retry') }}</button>
        </div>
        <p v-else-if="status !== 'ready'" role="status">{{ t('char.journal.' + status) }}</p>
        <template v-else-if="journal && (journal.journal_today || journal.journal_trace || sections.some(key => journal?.[key]) || journal.milestones?.length || journal.entries?.length || journal.discussed.length || agendaPeriods.some(period => journal?.agenda?.[period].length))">
          <article v-if="journal.journal_today || journal.journal_trace" class="journal-entry">
            <time :datetime="journal.as_of">{{ journal.as_of }}</time>
            <h3 v-if="journal.journal_title">{{ journal.journal_title }}</h3>
            <p v-if="journal.journal_today">{{ journal.journal_today }}</p>
            <blockquote v-if="journal.journal_trace" class="journal-trace">{{ journal.journal_trace }}</blockquote>
          </article>
          <time v-else :datetime="journal.as_of">{{ journal.as_of }}</time>
          <template v-for="period in agendaPeriods" :key="period">
            <section v-if="journal.agenda?.[period].length">
              <h3>{{ t('char.journal.agenda.' + period) }}</h3>
              <ul class="journal-agenda">
                <li v-for="entry in journal.agenda[period]" :key="entry.date + entry.time + entry.title">
                  <time :datetime="entry.date + (entry.time ? 'T' + entry.time : '')">
                    {{ period === 'today' ? entry.time : [entry.date.slice(5), entry.time].filter(Boolean).join(' ') }}
                  </time>
                  <span>{{ entry.title }}</span>
                  <button v-if="entry.kind === 'hobby'" type="button" :disabled="interacting"
                          @click="interact('try', entry.title)">{{ t('char.journal.tryTogether') }}</button>
                </li>
              </ul>
            </section>
          </template>
          <template v-for="key in sections" :key="key">
            <section v-if="journal[key]">
              <h3>{{ t('char.journal.' + key) }}</h3>
              <p>{{ journal[key] }}</p>
              <small v-if="key === 'journal_plan' && journal.follow_up_on" class="journal-follow-up">
                {{ t('char.journal.followUp', { date: journal.follow_up_on }) }}
              </small>
              <div v-if="key === 'journal_plan'" class="journal-actions">
                <button type="button" :disabled="interacting" @click="interact('ask', journal[key]!)">{{ t('char.journal.ask') }}</button>
                <button v-if="canFollow" type="button" :disabled="interacting || followingPlan"
                        @click="interact('follow', journal[key]!)">{{ t(followingPlan ? 'char.journal.followed' : 'char.journal.follow') }}</button>
              </div>
            </section>
          </template>
          <section v-if="journal.milestones?.some(entry => entry.text !== journal?.journal_month)">
            <h3>{{ t('char.journal.milestones') }}</h3>
            <ul>
              <template v-for="entry in [...journal.milestones].reverse()" :key="entry.date + entry.text">
                <li v-if="entry.text !== journal.journal_month">
                  <time :datetime="entry.date">{{ entry.date }}</time> {{ entry.text }}
                </li>
              </template>
            </ul>
          </section>
          <section v-if="journal.discussed.length">
            <h3>{{ t('char.journal.discussed') }}</h3>
            <ul>
              <li v-for="entry in journal.discussed" :key="entry.text">
                <time :datetime="entry.date">{{ entry.date }}</time> {{ entry.text }}
              </li>
            </ul>
          </section>
          <details v-if="journal.entries?.length" class="journal-history">
            <summary>{{ t('char.journal.entries') }}</summary>
            <article v-for="entry in [...journal.entries].reverse()" :key="entry.date">
              <time :datetime="entry.date">{{ entry.date }}</time>
              <h3 v-if="entry.title">{{ entry.title }}</h3>
              <p>{{ entry.text }}</p>
            </article>
          </details>
        </template>
        <p v-else role="status">{{ t('char.journal.empty') }}</p>
      </section>
    </div>
    <div v-show="journalTab === 'goals'" class="profile-panel">
      <section class="profile-paper">
        <CreativeGoals v-if="autonomy?.creative" :key="characters.currentId" :workspace="autonomy.creative"
                       :show-next="autonomy.enabled && autonomy.creative_enabled === true && autonomy.policy?.daily_model_limit !== 0" />
        <section v-if="autonomy?.stage_history?.length" class="stage-history">
          <h3>{{ t('char.autonomy.stageHistory') }}</h3>
          <ul>
            <li v-for="event in autonomy.stage_history.slice(0, 5)" :key="event.id">
              <time :datetime="new Date(event.at * 1000).toISOString()">{{ new Date(event.at * 1000).toLocaleString() }}</time>
              <strong>{{ t('char.autonomy.' + event.activity) }} · {{ t('char.autonomy.stageOutcome.' + event.outcome) }}</strong>
              <small v-if="event.retry_after">
                {{ t('char.autonomy.retryAfter', { time: new Date(event.retry_after * 1000).toLocaleString() }) }}
              </small>
            </li>
          </ul>
        </section>
        <p v-if="!autonomy?.creative?.goal && !autonomy?.creative?.past_goals?.length
                 && !autonomy?.creative?.activity?.length && !autonomy?.stage_history?.length">
          {{ t('char.profile.goalsEmpty') }}
        </p>
      </section>
    </div>
    <div v-show="journalTab === 'memory'" class="profile-panel">
      <section class="profile-paper">
        <LifeEvolution v-if="autonomy && characters.currentId && (autonomy.enabled || autonomy.plan || autonomy.biography?.length)"
                       :key="characters.currentId" :id="characters.currentId" :state="autonomy"
                       @updated="updateEvolution" />
        <p v-if="!autonomy || (!autonomy.enabled && !autonomy.plan && !autonomy.biography?.length)">
          {{ t('char.profile.memoryEmpty') }}
        </p>
      </section>
    </div>
    <div v-show="journalTab === 'permissions'" class="profile-panel">
      <section class="journal-entry">
        <div class="journal-header">
          <h3>{{ t('char.policy.title') }}</h3>
          <n-switch :value="autonomy?.enabled === true" :disabled="!autonomy || savingAutonomy"
                    :loading="savingAutonomy" :aria-label="t('char.autonomy.title')"
                    @update:value="toggleAutonomy" />
        </div>
        <p>{{ t('char.autonomy.description') }}</p>
        <div v-if="autonomy?.enabled" class="journal-header">
          <p>{{ t('char.policy.creative') }}</p>
          <n-switch :value="autonomy.creative_enabled === true" :disabled="savingAutonomy"
                    :aria-label="t('char.policy.creative')" @update:value="value => toggleAutonomy(value, 'creative')" />
        </div>
        <div v-if="autonomy?.enabled" class="journal-header">
          <p>{{ t('char.autonomy.stage') }}</p>
          <n-switch :value="autonomy.stage_allowed === true" :disabled="savingAutonomy"
                    :aria-label="t('char.autonomy.stage')" @update:value="value => toggleAutonomy(value, 'stage')" />
        </div>
        <div v-if="autonomy?.enabled" class="journal-header">
          <p>{{ t('char.policy.invitation') }}</p>
          <n-switch :value="autonomy.invite_allowed === true" :disabled="savingAutonomy"
                    :aria-label="t('char.policy.invitation')" @update:value="value => toggleAutonomy(value, 'invitation')" />
        </div>
        <template v-if="autonomy?.enabled && autonomy.policy">
          <p>{{ t('char.policy.summary', {
            limit: autonomy.policy.daily_model_limit,
            start: String(autonomy.policy.quiet_start).padStart(2, '0') + ':00',
            end: String(autonomy.policy.quiet_end).padStart(2, '0') + ':00',
          }) }}</p>
          <button v-if="!policyDraft" type="button" :disabled="savingAutonomy"
                  @click="policyDraft = { ...autonomy.policy }; policySaved = false">{{ t('char.policy.edit') }}</button>
          <form v-else class="policy-form" @submit.prevent="savePolicy">
            <fieldset :disabled="savingAutonomy">
              <label>{{ t('char.policy.budget') }}
                <select v-model.number="policyDraft.daily_model_limit">
                  <option v-for="limit in 5" :key="limit" :value="limit - 1">{{ limit - 1 }}</option>
                </select>
              </label>
              <label>{{ t('char.policy.start') }}
                <select v-model.number="policyDraft.quiet_start">
                  <option v-for="hour in hours" :key="hour" :value="hour">{{ String(hour).padStart(2, '0') }}:00</option>
                </select>
              </label>
              <label>{{ t('char.policy.end') }}
                <select v-model.number="policyDraft.quiet_end">
                  <option v-for="hour in hours" :key="hour" :value="hour">{{ String(hour).padStart(2, '0') }}:00</option>
                </select>
              </label>
            </fieldset>
            <p v-if="policyConflict" role="alert">{{ t('char.policy.distinct') }}</p>
            <button type="submit" :disabled="savingAutonomy || policyConflict">{{ t('settings.save') }}</button>
            <button type="button" :disabled="savingAutonomy" @click="policyDraft = undefined">{{ t('char.evolution.cancel') }}</button>
          </form>
          <p v-if="policySaved" role="status">{{ t('char.policy.saved') }}</p>
        </template>
      </section>

    </div>
  </section>
</template>

<style scoped>
.journal {
  display: grid;
  gap: 14px;
  padding: clamp(12px, 3vw, 24px);
  border: 1px solid #c4a78135;
  border-radius: 20px;
  background: #242321;
  color: #f0e6d8;
  overflow-wrap: anywhere;
}
.profile-header {
  position: relative;
  display: flex;
  align-items: center;
  gap: clamp(14px, 4vw, 26px);
  padding: clamp(18px, 5vw, 36px);
  border: 1px solid #beab8260;
  border-radius: 15px;
  background: radial-gradient(ellipse at top right, #57614a 0%, transparent 65%), #303930;
}
.profile-portrait {
  width: clamp(58px, 14vw, 92px);
  aspect-ratio: 1;
  flex: none;
  display: grid;
  place-items: center;
  overflow: hidden;
  border: 1px solid #d8c3a585;
  border-radius: 18px;
  background: #e7d5b8;
  color: #413a2b;
  font: 500 clamp(24px, 6vw, 41px)/1 Georgia, 'Noto Serif SC', serif;
}
.profile-portrait img { width: 100%; height: 100%; object-fit: cover; }
.profile-identity { min-width: 0; }
.profile-identity > p { color: #eee0c6; font-size: 13px; letter-spacing: .1em; }
.profile-identity h2 {
  margin: 3px 0 8px;
  color: #fff5e4;
  font: 500 clamp(27px, 6vw, 44px)/1.2 Georgia, 'Noto Serif SC', serif;
}
.profile-status { display: inline-flex; gap: 7px; align-items: center; font-size: 12px; color: #f1e0c7; }
.profile-status::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: #beab96; }
.profile-status-active::before { background: #c6dfaa; }
.profile-vitals {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 120px), 1fr));
  gap: 8px;
  margin: 0;
}
.profile-vitals > div {
  min-width: 0;
  padding: 10px 12px;
  border: 1px solid #c4a78135;
  border-radius: 10px;
  background: #303930;
}
.profile-vitals dt { color: #d6cab9; font-size: .78rem; }
.profile-vitals dd { margin: 5px 0 0; font-weight: 600; }
.profile-vitals meter { display: block; width: 100%; height: 8px; margin-top: 5px; }
.profile-panel { display: grid; min-width: 0; gap: 14px; }
.profile-section-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.profile-paper, .journal-entry {
  min-width: 0;
  padding: clamp(16px, 4vw, 26px);
  border-radius: 13px;
  background: #f1e7d8;
  color: #352d25;
}
.profile-paper > * + *, .journal-entry > * + * { margin-block-start: 12px; }
.profile-paper .stage-history { margin-block-start: 20px; }
.stage-history h3 { margin: 0 0 8px; font-size: 1rem; }
.stage-history ul { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; }
.stage-history li {
  display: grid;
  gap: 3px;
  padding: 10px 12px;
  border: 1px solid #d8cbb6;
  border-radius: 8px;
  background: #fff9ef;
}
.stage-history time, .stage-history small { color: #665640; font-size: .8rem; }
.journal-entry .work-date { margin-inline-start: 8px; font-weight: 400; }
.current-project { display: grid; gap: 10px; padding: clamp(13px, 4vw, 20px); border-radius: 10px; background: #e1e7d7; color: #283327; }
.current-project h4 { margin: 0; font: 600 clamp(18px, 4vw, 26px)/1.35 Georgia, 'Noto Serif SC', serif; }
.current-project button { justify-self: start; }
.project-meta { display: flex; justify-content: space-between; gap: 8px; color: #41513d; font-size: 12px; font-weight: 650; }
.next-step { display: grid; gap: 2px; padding-inline-start: 10px; border-inline-start: 2px solid #6e865b; }
.work-shelf h4, .work-heading { margin-block: 10px; }
.work-shelf h4 span, .work-heading span { margin-inline-start: 5px; color: #66513c; font-size: 12px; }
.work-card summary small { margin-inline-start: 8px; color: #685845; font-weight: 450; }
.work-card .work-content { white-space: pre-wrap; }
.journal .journal-entry .work-empty { color: #6a5844; padding: 8px 0; }
.profile-paper :deep(details), .journal-entry :deep(details) {
  margin-block: 9px;
  padding: 10px 12px;
  border: 1px solid #80674747;
  border-radius: 9px;
  background: #fcf5e8;
}
.profile-paper :deep(summary), .journal-entry :deep(summary) {
  color: #343e31;
  cursor: pointer;
  overflow-wrap: anywhere;
  font-weight: 650;
}
.profile-paper :deep(blockquote), .journal-entry :deep(blockquote) {
  margin-inline: 0;
  padding-inline-start: 12px;
  border-inline-start: 2px solid #8a795f;
}
.profile-paper :deep(select), .profile-paper :deep(textarea), .journal-entry select {
  box-sizing: border-box;
  max-width: 100%;
  padding: 6px 9px;
  border: 1px solid #79654f;
  border-radius: 6px;
  background: #fffaf0;
  color: #342b21;
}
.profile-alert { padding: 8px 12px; border-left: 3px solid #e8a38e; color: #ffd9cb; }
.journal-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin-top: 0.5rem;
}
.journal-following p {
  margin-bottom: 0.4rem;
}
.journal-agenda li {
  flex-wrap: wrap;
  display: flex;
  gap: 0.65rem;
  align-items: baseline;
}
.journal-agenda time {
  white-space: nowrap;
}
.journal-agenda time:empty {
  display: none;
}
.journal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ffffff16;
}
.journal time {
  font-size: 12px;
  color: #66513c;
}
.policy-form fieldset { display: flex; flex-wrap: wrap; gap: 12px; border: 0; padding: 0; margin: 8px 0; }
.policy-form label { display: grid; gap: 6px; }
.policy-form button { margin-inline-end: 8px; }
.journal-entry time {
  color: #6e5545;
}
.journal .journal-entry h3 {
  margin: 6px 0 10px;
  font: 500 23px/1.3 Georgia, 'Noto Serif SC', serif;
  color: #403028;
}
.journal .journal-entry p {
  margin-top: 6px;
  line-height: 1.85;
}
.journal-trace {
  width: fit-content;
  max-width: 100%;
  margin: 18px 0 0;
  padding: 10px 14px;
  border: 1px dashed #986c54;
  background: #f9ead6;
  font-family: Georgia, 'Noto Serif SC', serif;
  white-space: pre-wrap;
}
.journal-follow-up {
  display: block;
  margin-top: 6px;
  color: #dcc0a6;
}
.journal-history summary {
  cursor: pointer;
  color: #efcfaa;
}
.journal-history article {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #ffffff16;
}
.journal h3 {
  margin: 0 0 4px;
  font-size: 14px;
  color: #efcfaa;
}
.profile-paper h3 { color: #403028; }
.journal :deep(button:focus-visible), .journal :deep(summary:focus-visible),
.journal :deep(select:focus-visible), .journal :deep(textarea:focus-visible) {
  outline: 2px solid #ad7343;
  outline-offset: 3px;
}
.journal .profile-nav {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 5px;
  padding: 5px;
  border: 1px solid #f3e0be31;
  border-radius: 12px;
  background: #1b1d1b;
}
.journal .profile-nav button {
  min-height: 42px;
  margin: 0;
  padding: 6px;
  border: 1px solid transparent;
  background: transparent;
  color: #e5dcca;
}
.journal .profile-nav button[aria-pressed='true'] {
  border-color: #94a085;
  background: #dde3d2;
  color: #253127;
  font-weight: 700;
}
.journal .profile-nav button:hover:not([aria-pressed='true']) { background: #343b33; }
@media (max-width: 480px) {
  .journal .profile-nav { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.journal p, .journal ul {
  margin: 0;
  line-height: 1.65;
}
.journal ul {
  padding-inline-start: 18px;
}
.journal button {
  margin-top: 8px;
  padding: 6px 12px;
  border: 1px solid #ae8f7055;
  border-radius: 9px;
  background: #41342f;
  color: #fae8d2;
  cursor: pointer;
}
</style>
