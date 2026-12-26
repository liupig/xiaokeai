<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { api, type AutonomyStageActivity, type CharacterAutonomy, type CharacterCollaboration, type MemoryEpisode } from '../../api/client';
import { t } from '../../i18n';
import { useCharacterStore } from '../../stores/character';

const props = defineProps<{ id: number; state: CharacterAutonomy }>();
const biographyEntries = computed(() => (props.state.biography ?? []).filter(entry => entry.source !== 'simulation'));
const emit = defineEmits<{ updated: [value: CharacterAutonomy] }>();
const characters = useCharacterStore();
const note = ref('');
const editing = ref<string>();
const episodes = ref<MemoryEpisode[]>([]);
const episodeLoadFailed = ref(false);
let episodeRequest = 0;
const selectedEpisode = ref('');
const knowledgeEdit = ref<string>();
const knowledgeText = ref('');
const saving = ref(false);
const error = ref(false);
const partner = ref<number>();
const collaborationOpen = ref(false);
const collaborations = ref<CharacterCollaboration[]>([]);
const revision = ref(0);
const personality = computed(() => props.state.personality_evolution?.history ?? []);
const skills: AutonomyStageActivity[] = ['stretch', 'think', 'look'];

function characterName(id: number) {
  return characters.list.find(item => item.id === id)?.name ?? String(id);
}

async function change(action: () => Promise<void>) {
  if (saving.value) return;
  saving.value = true;
  error.value = false;
  try {
    await action();
  } catch {
    error.value = true;
  } finally {
    saving.value = false;
  }
}

function saveNote() {
  const text = note.value.trim();
  if (!text) return;
  void change(async () => {
    emit('updated', await api.saveBiography(props.id, text, editing.value));
    note.value = '';
    editing.value = undefined;
  });
}

function forget(id: string) {
  if (!window.confirm(t('char.evolution.deleteConfirm'))) return;
  void change(async () => {
    emit('updated', await api.deleteBiography(props.id, id));
    if (editing.value === id) {
      editing.value = undefined;
      note.value = '';
    }
  });
}

async function openBiography(event: Event) {
  const request = ++episodeRequest;
  if (!(event.target as HTMLDetailsElement).open) return;
  const id = props.id;
  episodeLoadFailed.value = false;
  try {
    const items = await api.listEpisodes(id);
    if (request !== episodeRequest || id !== props.id) return;
    episodes.value = items;
    if (!items.some(episode => String(episode.id) === selectedEpisode.value)) {
      selectedEpisode.value = '';
    }
  } catch {
    if (request === episodeRequest && id === props.id) episodeLoadFailed.value = true;
  }
}

function linkEpisode() {
  if (saving.value || episodeLoadFailed.value
      || !episodes.value.some(episode => String(episode.id) === selectedEpisode.value)) return;
  const id = Number(selectedEpisode.value);
  if (!Number.isSafeInteger(id) || id < 1) return;
  void change(async () => {
    emit('updated', await api.linkBiographyEpisode(props.id, id));
    selectedEpisode.value = '';
  });
}

function saveKnowledge() {
  const id = knowledgeEdit.value;
  const text = knowledgeText.value.trim();
  if (!id || !text) return;
  void change(async () => {
    emit('updated', await api.correctAutonomyKnowledge(props.id, id, text));
    knowledgeEdit.value = undefined;
    knowledgeText.value = '';
  });
}

function removeKnowledge(id: string) {
  if (!window.confirm(t('char.knowledge.confirmDelete'))) return;
  void change(async () => {
    emit('updated', await api.forgetAutonomyKnowledge(props.id, id));
    if (knowledgeEdit.value === id) knowledgeEdit.value = undefined;
  });
}

function rollback(evidence: string, activity?: AutonomyStageActivity) {
  void change(async () => emit('updated', await api.rollbackEvolution(props.id, evidence, activity)));
}

watch([collaborationOpen, revision], ([visible], _old, cleanup) => {
  if (!visible) return;
  const controller = new AbortController();
  async function refresh() {
    try {
      const result = await api.characterCollaborations(props.id, controller.signal);
      if (!controller.signal.aborted) collaborations.value = result;
    } catch {
      if (!controller.signal.aborted) error.value = true;
    }
  }
  const timer = window.setInterval(refresh, 15000);
  cleanup(() => {
    controller.abort();
    window.clearInterval(timer);
  });
  void refresh();
});

function collaborate() {
  const id = partner.value;
  if (!id) return;
  void change(async () => {
    await api.startCharacterCollaboration(props.id, id);
    revision.value++;
  });
}

function cancel(id: string) {
  void change(async () => {
    await api.cancelCharacterCollaboration(props.id, id);
    revision.value++;
  });
}
</script>

<template>
  <section class="evolution">
    <p v-if="error" role="alert">{{ t('char.journal.actionError') }}</p>
    <details v-if="state.creative_enabled || state.creative?.knowledge?.length">
      <summary>{{ t('char.knowledge.title') }}</summary>
      <p v-if="!state.creative?.knowledge?.length">{{ t('char.knowledge.empty') }}</p>
      <ul v-else>
        <li v-for="item in state.creative.knowledge" :key="item.id">
          <p>{{ item.lesson }}</p>
          <p>{{ t('char.knowledge.source', {
            name: item.source.kind === 'work' ? item.source.title : t('char.autonomy.' + item.source.activity),
          }) }} · {{ new Date(item.source.at * 1000).toLocaleString() }}</p>
          <blockquote v-if="item.source.kind === 'work'">{{ item.source.excerpt }}</blockquote>
          <p v-if="item.corrected_at">{{ t('char.knowledge.corrected') }}</p>
          <form v-if="knowledgeEdit === item.id" @submit.prevent="saveKnowledge">
            <label>{{ t('char.evolution.correction') }} <textarea v-model="knowledgeText" maxlength="320" rows="2" /></label>
            <button :disabled="saving || !knowledgeText.trim()">{{ t('char.evolution.save') }}</button>
            <button type="button" @click="knowledgeEdit = undefined">{{ t('char.evolution.cancel') }}</button>
          </form>
          <button v-else type="button" :disabled="saving" @click="knowledgeEdit = item.id; knowledgeText = item.lesson">
            {{ t('char.evolution.correction') }}
          </button>
          <button type="button" :disabled="saving" @click="removeKnowledge(item.id)">{{ t('char.evolution.delete') }}</button>
        </li>
      </ul>
    </details>
    <details @toggle="openBiography">
      <summary>{{ t('char.evolution.biography') }}</summary>
      <form @submit.prevent="saveNote">
        <label>
          {{ t(editing ? 'char.evolution.correction' : 'char.evolution.note') }}
          <textarea v-model="note" maxlength="500" rows="2" />
        </label>
        <button :disabled="saving || !note.trim()">{{ t('char.evolution.save') }}</button>
        <button v-if="editing" type="button" @click="editing = undefined; note = ''">{{ t('char.evolution.cancel') }}</button>
      </form>
      <p v-if="episodeLoadFailed" role="status">{{ t('char.journal.actionError') }}</p>
      <form v-if="episodes.length" @submit.prevent="linkEpisode">
        <label>
          {{ t('char.evolution.source.conversation') }}
          <select v-model="selectedEpisode">
            <option value="" disabled>{{ t('char.evolution.source.conversation') }}</option>
            <option v-for="episode in episodes" :key="episode.id" :value="String(episode.id)">{{ episode.summary }}</option>
          </select>
        </label>
        <button :disabled="saving || episodeLoadFailed || !selectedEpisode">{{ t('char.evolution.link') }}</button>
      </form>
      <p v-if="!biographyEntries.length">{{ t('char.profile.noRecord') }}</p>
      <ul v-else>
        <li v-for="entry in biographyEntries" :key="entry.id">
          <p>{{ new Date(entry.at * 1000).toLocaleString() }} · {{ t('char.evolution.source.' + entry.source) }}</p>
          <p v-if="entry.source === 'creative' && entry.work_title">
            {{ t('char.goals.evidence.publication', { title: entry.work_title, revision: entry.revision ?? 1 }) }}
          </p>
          <p v-else-if="entry.note">{{ entry.note }}</p>
          <p v-else-if="entry.episode_id">
            {{ episodes.find(episode => Number(episode.id) === entry.episode_id)?.summary
              ?? t('char.evolution.episodeUnavailable') }}
          </p>
          <p v-else-if="entry.activity">
            {{ t('char.autonomy.' + entry.activity) }}
            <span v-if="entry.source === 'stage'"> · {{ t('char.autonomy.stageOutcome.' + entry.outcome) }}</span>
          </p>
          <p v-if="entry.correction">{{ t('char.evolution.correction') }} · {{ entry.correction }}</p>
          <button type="button" :disabled="saving" @click="editing = entry.id; note = entry.correction ?? ''">
            {{ t('char.evolution.correction') }}
          </button>
          <button type="button" :disabled="saving" @click="forget(entry.id)">{{ t('char.evolution.delete') }}</button>
        </li>
      </ul>
    </details>
    <details>
      <summary>{{ t('char.evolution.personality') }}</summary>
      <p>{{ t('char.evolution.practiceBias', { value: state.personality_evolution?.practice_bias ?? 0 }) }}</p>
      <ul>
        <li v-for="entry in personality" :key="entry.id">
          {{ new Date(entry.at * 1000).toLocaleString() }} · {{ entry.before }} → {{ entry.after }}
          · {{ t('char.evolution.' + entry.reason) }}
          <span v-if="entry.evidence.length">
            {{ entry.evidence.map(evidence => evidence.day).filter(Boolean).join(' · ') }}
          </span>
        </li>
      </ul>
      <button v-if="personality[0]?.reason === 'repeated_practice'" type="button" :disabled="saving"
              @click="rollback(personality[0].id)">{{ t('char.evolution.rollback') }}</button>
    </details>
    <details>
      <summary>{{ t('char.evolution.skills') }}</summary>
      <template v-for="activity in skills" :key="activity">
        <p v-if="state.stage_skills?.[activity]">
          {{ t('char.autonomy.' + activity) }} · {{ t('char.evolution.skillValue', {
            value: state.stage_skills[activity]!.readiness, count: state.stage_skills[activity]!.samples,
          }) }}
          <button v-if="!state.stage_skills[activity]!.rolled_back" type="button" :disabled="saving"
                  @click="rollback(state.stage_skills[activity]!.event_id, activity)">{{ t('char.evolution.rollback') }}</button>
        </p>
      </template>
    </details>
    <details v-if="state.world">
      <summary>{{ t('char.evolution.world') }}</summary>
      <p>{{ t('char.evolution.world.' + state.world.status) }}</p>
      <p v-if="state.world.expires_at">
        {{ state.world.available_actions.map(action => t('char.autonomy.' + action)).join(' · ') }}
        · {{ t('char.evolution.until', { time: new Date(state.world.expires_at * 1000).toLocaleTimeString() }) }}
      </p>
    </details>
    <details @toggle="collaborationOpen = ($event.target as HTMLDetailsElement).open">
      <summary>{{ t('char.evolution.collaboration') }}</summary>
      <form v-if="state.enabled" @submit.prevent="collaborate">
        <label>
          {{ t('char.evolution.partner') }}
          <select v-model="partner">
            <option :value="undefined" disabled>{{ t('char.evolution.partner') }}</option>
            <option v-for="item in characters.list.filter(item => item.id !== id)" :key="item.id" :value="item.id">
              {{ item.name }}
            </option>
          </select>
        </label>
        <button :disabled="saving || !partner">{{ t('char.evolution.authorize') }}</button>
      </form>
      <ul>
        <li v-for="item in collaborations" :key="item.id">
          <p>{{ characterName(item.first_id) }} · {{ characterName(item.second_id) }}
            · {{ item.rounds }}/{{ item.round_limit }} · {{ t('char.evolution.session.' + item.status) }}</p>
          <p v-for="step in item.events" :key="step.round">
            {{ characterName(step.actor_id) }} · {{ t('char.evolution.step.' + step.activity) }}
          </p>
          <button v-if="item.status === 'active'" type="button" :disabled="saving" @click="cancel(item.id)">
            {{ t('char.evolution.cancel') }}
          </button>
        </li>
      </ul>
    </details>
  </section>
</template>

<style scoped>
.evolution { display: grid; gap: 8px; }
details { padding: 6px 0; }
summary { cursor: pointer; }
textarea { width: 100%; }
button { margin-inline-end: 6px; }
p { overflow-wrap: anywhere; }
</style>
