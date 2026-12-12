<script setup lang="ts">
import { onUnmounted } from 'vue';
import type { CharacterAutonomy, PersonalArtifact, PersonalProject } from '../../api/client';
import { i18n, t } from '../../i18n';

defineProps<{ name: string; life?: CharacterAutonomy['personal_life']; enabled: boolean }>();
const emit = defineEmits<{ ask: [] }>();
let audio: AudioContext | undefined;

function artifactText(project: PersonalProject, method: PersonalArtifact['method'], artifact?: PersonalArtifact) {
  const locale = i18n.global.locale.value;
  return artifact?.texts?.[locale] ?? artifact?.texts?.en
    ?? t('char.personal.work.' + project.topic + '.' + method, { motif: motif(project) });
}

function download(project: PersonalProject, artifact: PersonalArtifact) {
  const file = new Blob([artifactText(project, artifact.method, artifact)], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'xiaokeai-' + project.id.replace(':', '-') + '.txt';
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function play(artifact: PersonalArtifact) {
  if (!artifact.notes?.length) return;
  if (audio) void audio.close().catch(() => {});
  const context = new AudioContext();
  audio = context;
  void context.resume().catch(() => {});
  let cursor = context.currentTime + 0.06;
  for (const [pitch, beats] of artifact.notes) {
    const duration = beats * 0.4;
    if (pitch) {
      const oscillator = context.createOscillator();
      const volume = context.createGain();
      oscillator.frequency.value = 440 * 2 ** ((pitch - 69) / 12);
      volume.gain.setValueAtTime(0, cursor);
      volume.gain.linearRampToValueAtTime(0.13, cursor + 0.02);
      volume.gain.linearRampToValueAtTime(0, cursor + duration);
      oscillator.connect(volume).connect(context.destination);
      oscillator.start(cursor);
      oscillator.stop(cursor + duration);
    }
    cursor += duration;
  }
  window.setTimeout(() => {
    if (audio === context) audio = undefined;
    if (context.state !== 'closed') void context.close().catch(() => {});
  }, (cursor - context.currentTime) * 1000 + 100);
}

onUnmounted(() => {
  if (audio) void audio.close().catch(() => {});
  audio = undefined;
});

function motif(project: PersonalProject) {
  return t('char.personal.motif.' + project.motif);
}

function title(project: PersonalProject) {
  return t('char.personal.title.' + project.topic, { motif: motif(project) });
}

function chapterText(project: PersonalProject, chapter: PersonalProject['chapters'][number]) {
  let kind: string = chapter.kind;
  if (chapter.kind === 'began' && project.builds_on_previous) kind = 'resumed';
  if (chapter.kind === 'revision' && chapter.chosen_method === chapter.method) kind = 'changed';
  return t('char.personal.chapter.' + kind, {
    motif: motif(project),
    method: t('char.personal.method.' + chapter.method),
  });
}
</script>

<template>
  <section class="personal-life" aria-labelledby="personal-life-title">
    <header>
      <h3 id="personal-life-title">{{ t('char.personal.heading', { name }) }}</h3>
    </header>

    <article v-if="life?.project">
      <h4>{{ title(life.project) }}</h4>
      <p>{{ t('char.personal.intent.' + life.project.topic, { motif: motif(life.project) }) }}</p>
      <ol class="personal-timeline">
        <li v-for="chapter in life.project.chapters" :key="chapter.day">
          <time :datetime="chapter.day">{{ chapter.day }}</time>
          <p>{{ chapterText(life.project, chapter) }}</p>
          <details v-if="chapter.draft || chapter.kind !== 'began'">
            <summary>{{ t('char.personal.draft') }}</summary>
            <p class="personal-artifact">
              {{ artifactText(life.project, chapter.method, chapter.draft) }}
            </p>
            <button v-if="chapter.draft?.notes" type="button" @click="play(chapter.draft)">{{ t('char.personal.listen') }}</button>
          </details>
        </li>
      </ol>
    </article>

    <div v-if="life?.works?.length" class="personal-works">
      <h4>{{ t('char.personal.works') }}</h4>
      <details v-for="work in life.works" :key="work.id">
        <summary>{{ title(work) }} <time :datetime="work.finished_on">{{ work.finished_on }}</time></summary>
        <p class="personal-artifact">
          {{ artifactText(work, work.artifact.method, work.artifact) }}
        </p>
        <button v-if="work.artifact.notes" type="button" @click="play(work.artifact)">{{ t('char.personal.listen') }}</button>
        <button v-if="work.artifact.texts" type="button" @click="download(work, work.artifact)">{{ t('char.personal.download') }}</button>
        <ol class="personal-timeline">
          <li v-for="chapter in work.chapters" :key="chapter.day">
            <time :datetime="chapter.day">{{ chapter.day }}</time>
            <p>{{ chapterText(work, chapter) }}</p>
          </li>
        </ol>
      </details>
    </div>
    <p v-if="!life?.project && !life?.works?.length">
      {{ t(enabled ? 'char.personal.firstProject' : 'char.personal.enableLife') }}
    </p>
    <button v-else-if="enabled" type="button" class="ask-project" @click="emit('ask')">{{ t('char.personal.ask') }}</button>
  </section>
</template>

<style scoped>
.personal-life { display: grid; gap: 12px; padding: 14px 16px; border: 1px solid #d4b47a66; border-radius: 12px; }
.personal-life header { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.personal-life h3, .personal-life h4, .personal-life p { margin: 0; }
.personal-life header span, .personal-life time { font-size: 0.8em; opacity: 0.75; }
.personal-life article, .personal-works { display: grid; gap: 8px; }
.personal-timeline { list-style: none; display: grid; gap: 8px; margin: 0; padding-inline-start: 10px; border-inline-start: 1px solid #d4b47a66; }
.personal-works summary { cursor: pointer; }
.personal-works time { margin-inline-start: 6px; }
.personal-artifact { white-space: pre-line; line-height: 1.65; padding-block: 10px; }
.ask-project { justify-self: start; }
</style>
