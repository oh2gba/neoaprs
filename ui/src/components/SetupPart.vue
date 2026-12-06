<script setup lang="ts">
// A thin line with a word in its middle, parting the rows of a radio's Set-up (Sound, Control, Keying, Level).
defineProps<{ word: string }>();
</script>

<template>
  <div class="setuppart" role="separator" :aria-label="word">
    <span aria-hidden="true">{{ word }}</span>
  </div>
</template>

<style scoped>
.setuppart {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 0 4px;
  color: var(--muted);
  font-size: 0.85em;
  font-weight: 600;
}
.setuppart::before,
.setuppart::after {
  content: "";
  flex: 1;
  border-top: 1px solid var(--border);
}
</style>
