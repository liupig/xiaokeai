<script setup lang="ts">
import { ref, watch } from 'vue';
import { api, type AutonomyInvitation, type AutonomyInvitationResponse } from '../../api/client';
import { stage } from '../../engine/stage';
import { t } from '../../i18n';
import { useChatStore } from '../../stores/chat';

const props = defineProps<{ characterId: number; eligible: boolean; name: string }>();
const invitation = ref<AutonomyInvitation | null>(null);
const saving = ref(false);
const error = ref(false);
const chat = useChatStore();

watch(() => [props.characterId, props.eligible] as const, ([id, eligible], _old, cleanup) => {
  invitation.value = null;
  error.value = false;
  if (!eligible || !id) return;
  const controller = new AbortController();
  let checking = false;
  async function check() {
    if (checking || saving.value || controller.signal.aborted) return;
    if (document.visibilityState !== 'visible' || stage.motion.active || stage.danceLive
        || stage.director.state !== 'idle') {
      invitation.value = null;
      return;
    }
    checking = true;
    try {
      const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(3500)]);
      const state = await api.characterAutonomy(id, signal);
      let candidate = state.invitation;
      if (!candidate && state.invitation_due && !controller.signal.aborted
          && document.visibilityState === 'visible' && !stage.motion.active) {
        candidate = (await api.checkAutonomyInvitation(id)).invitation;
      }
      if (!controller.signal.aborted && !saving.value && document.visibilityState === 'visible') {
        invitation.value = candidate;
      }
    } catch {
      if (!controller.signal.aborted) invitation.value = null;
    } finally {
      checking = false;
    }
  }
  const timer = window.setInterval(check, 12000);
  document.addEventListener('visibilitychange', check);
  cleanup(() => {
    controller.abort();
    window.clearInterval(timer);
    document.removeEventListener('visibilitychange', check);
  });
  void check();
}, { immediate: true });

async function answer(response: AutonomyInvitationResponse) {
  const id = props.characterId;
  const offer = invitation.value;
  if (!offer || saving.value || !props.eligible || document.visibilityState !== 'visible') return;
  saving.value = true;
  error.value = false;
  try {
    const result = await api.answerAutonomyInvitation(id, offer.id, response);
    if (props.characterId !== id) return;
    invitation.value = null;
    if (result.accepted && response === 'accepted' && props.eligible) {
      const sent = await chat.send(t('char.autonomy.invitePrompt'));
      if (props.characterId === id) error.value = sent !== 'sent' && sent !== 'hold';
    }
  } catch {
    if (props.characterId === id) error.value = true;
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <aside v-if="invitation || error" class="autonomy-invitation" aria-live="polite">
    <template v-if="invitation">
      <p>{{ t('char.autonomy.inviteText', { name }) }}</p>
      <div class="autonomy-invitation-actions">
        <button type="button" :disabled="saving" @click="answer('accepted')">{{ t('char.autonomy.inviteAccept') }}</button>
        <button type="button" :disabled="saving" @click="answer('declined')">{{ t('char.autonomy.inviteDecline') }}</button>
      </div>
    </template>
    <p v-if="error" role="alert">{{ t('char.journal.actionError') }}</p>
  </aside>
</template>

<style scoped>
.autonomy-invitation {
  position: fixed;
  z-index: 89;
  right: 20px;
  top: 82px;
  width: min(320px, calc(100vw - 40px));
  padding: 14px 16px;
  background: #302724;
  color: #f6e5d5;
  border: 1px solid #d4b47a66;
  border-radius: 12px;
}
.autonomy-invitation p { margin: 0 0 8px; }
.autonomy-invitation-actions { display: flex; gap: 8px; }
.autonomy-invitation button {
  padding: 5px 10px;
  border: 1px solid #d4b47a66;
  border-radius: 6px;
  background: #493b34;
  color: inherit;
  cursor: pointer;
}
</style>
