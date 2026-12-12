<script setup lang="ts">
import { computed } from 'vue';
import type { CharacterAutonomy } from '../../api/client';
import { t } from '../../i18n';

const props = defineProps<{ workspace: NonNullable<CharacterAutonomy['creative']>; showNext: boolean }>();
const goals = computed(() => [
  ...(props.workspace.goal ? [props.workspace.goal] : []),
  ...(props.workspace.past_goals ?? []),
]);
const nextWork = computed(() => props.showNext && props.workspace.next_at && props.workspace.status === 'resting'
  ? new Date(props.workspace.next_at * 1000)
  : undefined);
</script>

<template>
  <section v-if="goals.length || workspace.activity?.length" class="goals-layout">
    <h3 v-if="goals.length" class="section-title">{{ t('char.goals.title') }}</h3>
    <details v-for="(goal, index) in goals" :key="goal.id" :open="index === 0" class="goal-card">
      <summary class="goal-summary">
        <span class="goal-title">{{ goal.title }}</span>
        <span class="goal-status" :class="{ 'goal-active': goal.status === 'active' }">{{ t('char.goals.status.' + goal.status) }}</span>
      </summary>
      <div class="goal-body">
        <p class="motivation">{{ goal.motivation }}</p>
        <p v-if="goal.abandonment_reason" class="motivation">{{ goal.abandonment_reason }}</p>
        <div class="goal-meta">
          <time :datetime="goal.target_date">{{ t('char.goals.target', { day: goal.target_date }) }}</time>
          <div v-if="goal.milestones.length" class="goal-progress">
            <progress :aria-label="goal.title" :max="goal.milestones.length" :value="goal.milestones.filter(step => step.evidence).length" />
            <span>{{ goal.milestones.filter(step => step.evidence).length }} / {{ goal.milestones.length }}</span>
          </div>
        </div>
        <ol class="milestones">
          <li v-for="(step, i) in goal.milestones" :key="i" :class="{ 'milestone-complete': step.evidence }">
            <span class="step-number" aria-hidden="true">{{ i + 1 }}</span>
            <div class="step-content">
              <span class="step-title">{{ step.title }}</span>
              <span v-if="step.evidence?.kind === 'stage_playback'" class="step-state">
                {{ t('char.goals.evidence.stage_playback', { action: t('char.autonomy.' + step.evidence.stage_action) }) }}
                · {{ new Date(step.evidence.at * 1000).toLocaleDateString() }}
              </span>
              <span v-else-if="step.evidence" class="step-state">
                {{ t('char.goals.evidence.' + step.evidence.kind, { title: step.evidence.title, revision: step.evidence.revision }) }}
                · {{ new Date(step.evidence.at * 1000).toLocaleDateString() }}
              </span>
              <span v-else class="step-state">{{ t('char.goals.pending.' + step.evidence_type) }}</span>
              <blockquote v-if="step.evidence && 'excerpt' in step.evidence && step.evidence.excerpt">
                {{ step.evidence.excerpt }}
              </blockquote>
            </div>
          </li>
        </ol>
        <details v-if="goal.adjustments.length" class="goal-log">
          <summary>{{ t('char.goals.adjustments') }}</summary>
          <ul class="log-list">
            <li v-for="item in goal.adjustments" :key="item.at">
              <time :datetime="new Date(item.at * 1000).toISOString()">{{ new Date(item.at * 1000).toLocaleDateString() }}</time>
              <span>{{ item.reason }}</span>
            </li>
          </ul>
        </details>
      </div>
    </details>
    <time v-if="nextWork" class="next-work" :datetime="nextWork.toISOString()">
      {{ t('char.goals.next', { date: nextWork.toLocaleString() }) }}
    </time>
    <details v-if="workspace.activity?.length" class="goal-log">
      <summary>{{ t('char.goals.timeline') }}</summary>
      <ol class="log-list">
        <li v-for="item in workspace.activity" :key="item.at">
          <time :datetime="new Date(item.at * 1000).toISOString()">{{ new Date(item.at * 1000).toLocaleString() }}</time>
          <span>
            {{ t('char.goals.action.' + item.action) }}
            <template v-if="item.stage_action && item.outcome">
              · {{ t('char.autonomy.' + item.stage_action) }} · {{ t('char.autonomy.stageOutcome.' + item.outcome) }}
            </template>
            <template v-else-if="item.reason"> · {{ item.reason }}</template>
          </span>
        </li>
      </ol>
    </details>
  </section>
</template>

<style scoped>
.goals-layout { display: grid; gap: 12px; min-width: 0; }
.section-title { margin: 0; font-size: 1rem; }
.goals-layout .goal-card, .goals-layout .goal-log {
  margin: 0;
  padding: 0;
  border: 1px solid #d8cbb6;
  border-radius: 12px;
  background: #fff9ef;
}
.goal-summary, .goal-log > summary {
  padding: 14px clamp(12px, 3vw, 22px);
}
.goal-summary {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: start;
  gap: 10px;
}
.goal-summary::-webkit-details-marker { display: none; }
.goal-summary::before { content: '›'; font-size: 1.2rem; line-height: 1.25; }
.goal-card[open] > .goal-summary::before { transform: rotate(90deg); }
.goal-title { font-size: clamp(1rem, 1.9vw, 1.22rem); line-height: 1.5; }
.goal-status {
  padding: 3px 8px;
  border-radius: 6px;
  background: #eee4d4;
  color: #63533f;
  font-size: .75rem;
  text-align: center;
}
.goal-active { background: #e1e8d8; color: #344a31; }
.goal-body { padding: 0 clamp(12px, 3vw, 22px) clamp(14px, 3vw, 22px); }
.motivation { margin: 0 0 14px; line-height: 1.75; color: #594d40; }
.goal-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 16px;
  padding: 10px 12px;
  border-radius: 8px;
  background: #eee7d9;
  color: #534635;
  font-size: .8rem;
}
.goal-progress { display: inline-flex; align-items: center; gap: 8px; font-variant-numeric: tabular-nums; }
.goal-progress progress { width: 64px; height: 8px; accent-color: #537050; }
.milestones, .log-list { margin: 0; padding: 0; list-style: none; }
.milestones { margin-block: 10px; }
.milestones:empty { display: none; }
.milestones > li {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr);
  gap: 10px;
  padding: 11px 0;
}
.milestones > li + li, .log-list > li + li { border-top: 1px solid #e4d8c7; }
.step-number {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: #eee6d7;
  color: #5f4a32;
  font-size: .75rem;
  font-weight: 650;
}
.step-content { display: grid; gap: 4px; min-width: 0; }
.step-title { color: #342d24; font-weight: 600; line-height: 1.5; }
.step-state, .log-list time { color: #665640; font-size: .8rem; }
.milestone-complete .step-number { background: #e1e8d8; color: #344a31; }
.step-content blockquote { margin-block: 4px 0; white-space: pre-wrap; }
.next-work {
  display: block;
  padding: 10px 12px;
  border-inline-start: 3px solid #748663;
  border-radius: 6px;
  background: #e5e9da;
  color: #374634;
  font-size: .85rem;
}
.log-list { padding: 0 14px; }
.log-list > li { display: grid; gap: 3px; padding: 10px 0; }
@media (max-width: 480px) {
  .goal-summary { grid-template-columns: auto minmax(0, 1fr); gap: 5px 8px; }
  .goal-status { grid-column: 2; justify-self: start; }
}
</style>
