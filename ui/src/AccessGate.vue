<script setup lang="ts">
// Asks the daemon whether this device may enter and shows the key screen until the right key is
// typed; only then is App mounted. While no key is taken (network access off) the screen has no field and
// says to open the page from NeoAPRS. A key in the address (`#key=...`) is taken out of the address
// and sent first, so that a phone opened from the settings code needs no key screen. In NeoAPRS's own
// window a page that is not let in asks the window to open it again.
import { onMounted, ref } from "vue";
import App from "@/App.vue";
import KeyScreen from "@/components/KeyScreen.vue";
import { askWindow, login, probe, takeKey } from "@/lib/access";

const state = ref<"checking" | "open" | "locked" | "closed">("checking");

onMounted(async () => {
  const key = takeKey();
  let now = await probe();
  if (now === "locked" && key !== "" && (await login(key)) === "") now = "open";
  state.value = now;
  if (now !== "open") askWindow();
});
</script>

<template>
  <KeyScreen v-if="state === 'locked' || state === 'closed'" :closed="state === 'closed'" @opened="state = 'open'" />
  <App v-else-if="state === 'open'" />
</template>
