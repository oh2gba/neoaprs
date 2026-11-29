<script setup lang="ts">
// The Digipeater tab: the Digipeater group of the settings (each radio's Enable and each pair of
// radios), then the list of what the station repeated and passed (DigiLog).
import DigiLog from "@/components/DigiLog.vue";
import SettingsForm from "@/components/SettingsForm.vue";
</script>

<template>
  <SettingsForm scope="digipeater"><DigiLog /></SettingsForm>
</template>
