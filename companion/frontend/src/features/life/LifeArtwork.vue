<script setup lang="ts">
import { computed, ref } from 'vue';
import type { LifeItem } from './stageLife';

const props = defineProps<{ item?: LifeItem }>();
const failedPhoto = ref('');
const photo = computed(() => {
  const url = props.item?.category === 'vehicle' && props.item.photo;
  return url && url !== failedPhoto.value ? url : '';
});
const src = computed(() => {
  if (photo.value) return photo.value;
  const item = props.item;
  if (!item) return '/assets/life/card.png';
  if (item.id === 'rain' || item.id === 'stars') return '/assets/life/room.jpg';
  return `/assets/life/${item.art || item.id}.${item.category === 'home' ? 'jpg' : 'png'}`;
});
</script>

<template>
  <img :key="src" :src="src" :alt="item?.name || ''" :class="{ 'vehicle-photo': photo }"
       @error="photo && (failedPhoto = photo)" />
</template>
