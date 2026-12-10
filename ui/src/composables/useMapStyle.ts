// The base map's style for the station map: made of the daemon's files, the satellite pictures of the
// map's box (only in that look), the look, the colour scheme and the language, all in one key; when
// the key changes the style is set again, once. When the daemon makes the files again their addresses
// change, so that the archive reader starts afresh. The credits are read from the style set, and whether
// it draws the satellite pictures (`pictures`).
import { computed, ref, shallowRef, watch, type Ref } from "vue";
import type { Map as MapLibreMap, StyleSpecification } from "maplibre-gl";
import { locale } from "@/i18n";
import { useMapLook } from "@/composables/useMapLook";
import type { DaemonContext } from "@/composables/useDaemonContext";
import { archiveUrl, archivesPresent, glyphsUrl, imageryTiles } from "@/lib/basemap";
import { BASEMAP_FILE, WORLD_FILE, basemapStyle, creditsOf, type Archives, type Imagery } from "@/lib/basemapstyle";
import { filesKey } from "@/lib/mapfetch";
import { SATELLITE } from "@/lib/maplooks";

interface Needs {
  page: Pick<DaemonContext, "map" | "dark">;
  /** which of the two files the daemon has (useMapNote) */
  files: Ref<{ detail: boolean; world: boolean }>;
  /** the sources that could not be read (useMapNote), forgotten when the files change */
  unreadable: Ref<string[]>;
  /** the map, null before it is made and after it is gone */
  map: () => MapLibreMap | null;
}

export function useMapStyle({ page, files, unreadable, map }: Needs) {
  const look = useMapLook();
  // counts the times the files were made again: the addresses carry it
  const generation = ref(0);
  // the style set last (its key) and its files
  let [shown, shownFiles] = ["", ""];
  const credits = shallowRef<string[]>([]);

  const archives = (): Archives => {
    const again = generation.value > 0 ? String(generation.value) : "";
    return {
      detail: files.value.detail ? archiveUrl(BASEMAP_FILE, again) : null,
      world: files.value.world ? archiveUrl(WORLD_FILE, again) : null,
    };
  };
  /** The satellite pictures for the map's box (none without a position); asked of the daemon only by that look. */
  function imagery(): Imagery | null {
    const box = page.map.value?.box;
    if (look.value !== SATELLITE || !box || box.length !== 4) return null;
    return { tiles: imageryTiles(), bounds: [box[0], box[1], box[2], box[3]] };
  }
  const key = computed(() => JSON.stringify([archives(), imagery(), look.value, page.dark.value, locale.value]));

  let pictures = false;

  /** The style as it is now; the map is given it (`map.setStyle`, or a new map) and its key is noted. */
  function current(): StyleSpecification {
    const drawn = imagery();
    pictures = drawn !== null;
    const style = basemapStyle({ ...archives(), imagery: drawn }, page.dark.value, glyphsUrl(), look.value);
    [shown, shownFiles] = [key.value, JSON.stringify(archives())];
    credits.value = creditsOf(style);
    return style;
  }

  watch(key, (now) => {
    const shownOn = map();
    if (!shownOn || now === shown) return;
    if (JSON.stringify(archives()) !== shownFiles) unreadable.value = [];
    shownOn.setStyle(current());
  });

  let seen: string | null = filesKey(page.map.value);
  const mapFiles = computed(() => filesKey(page.map.value));
  watch(mapFiles, async (now) => {
    if (now === null || now === seen) return;
    const again = seen !== null;
    seen = now;
    const present = await archivesPresent();
    if (again) generation.value += 1;
    files.value = present;
  });

  return { current, credits, pictures: () => pictures };
}
