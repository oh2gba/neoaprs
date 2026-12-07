<script setup lang="ts">
// The (i) of a box heading on the Email, Nearby, Bulletins and Objects tabs: it opens the scene's pop-up
// (ExplainInfo) with its picture (ScenePicture) and two lines (lib/scenes.ts), drawn with the station's own call.
import { computed, inject } from "vue";
import ExplainInfo from "@/components/ExplainInfo.vue";
import ScenePicture from "@/components/ScenePicture.vue";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { CALLS } from "@/help/calls";
import { sceneTexts, type SceneName } from "@/lib/scenes";

const props = defineProps<{ scene: SceneName }>();
const page = inject(DAEMON_KEY, null);
const call = computed(() => page?.call.value || CALLS.me);
const texts = computed(() => sceneTexts(props.scene, call.value));
</script>

<template>
  <ExplainInfo :label="texts.label" :title="texts.title" :lines="texts.lines">
    <ScenePicture :scene="scene" :call="call" :label="texts.picture" />
  </ExplainInfo>
</template>
