<script setup lang="ts">
// What a click on a packet opens: a few plain facts about it.
import { computed } from "vue";
import RouteText from "@/components/RouteText.vue";
import { useRadios } from "@/composables/useRadios";
import { packetFacts } from "@/lib/packetview";
import type { PacketRow } from "@/protocol/protocol";

const props = defineProps<{ row: PacketRow }>();
const radios = useRadios();
const facts = computed(() => packetFacts(props.row, radios.all.value));
</script>

<template>
  <div class="packet-detail">
    <dl class="card-fields">
      <template v-for="fact in facts" :key="fact.label">
        <dt>{{ fact.label }}</dt>
        <dd>
          <RouteText v-if="fact.route" :text="fact.text" /><template v-else>{{ fact.text }}</template>
        </dd>
      </template>
    </dl>
  </div>
</template>
