<script setup lang="ts">
// The small menu of a tab with folding boxes (useFoldMenu): Collapse all and Expand all. It behaves as every menu
// of the page (useContextMenu); the owner opens it and handles `close`.
import { ref } from "vue";
import { useContextMenu } from "@/composables/useContextMenu";
import { foldAll } from "@/composables/useFoldMenu";
import { t } from "@/i18n";

const props = defineProps<{ pane: HTMLElement; x: number; y: number }>();
const emit = defineEmits<{ close: [] }>();

const list = ref<HTMLElement | null>(null);
const buttons = ref<HTMLElement[]>([]);
const menu = useContextMenu({
  x: () => props.x,
  y: () => props.y,
  trigger: () => props.pane,
  list,
  buttons,
  close: () => emit("close"),
});
const ITEMS = [
  { id: "collapse", open: false, label: "fold.collapse_all" },
  { id: "expand", open: true, label: "fold.expand_all" },
] as const;

function choose(open: boolean): void {
  menu.done();
  foldAll(props.pane, open);
}
</script>

<template>
  <ul
    ref="list"
    class="ctxmenu foldmenu"
    role="menu"
    :aria-label="t('fold.menu_label')"
    :style="{ left: `${menu.at.value.left}px`, top: `${menu.at.value.top}px` }"
    @keydown="menu.onKey"
    @contextmenu.prevent
  >
    <li v-for="(item, index) in ITEMS" :key="item.id" role="none">
      <button
        :ref="(el) => (buttons[index] = el as HTMLElement)"
        type="button"
        role="menuitem"
        class="ctxmenu-item"
        tabindex="-1"
        :data-item="item.id"
        @click="choose(item.open)"
      >
        {{ t(item.label) }}
      </button>
    </li>
  </ul>
</template>
