<script setup lang="ts">
// The daemon's settings, one field per key in the form's scope (the Settings tab, or the My station
// tab with the keys the beacon sends), in groups (SettingsGroup). There is no Save button: a choice
// applies at once and a typed field on Enter or blur, after the page's check and then the daemon's;
// a wrong one shows under its field with the typed text kept. The Undo toast and screen-reader line
// belong to useSettings, shared with the other tab. The slot `after` adds to a field of the page's
// (the My station tab's Send on); the slot `legend` goes beside the first group's title (the My station tab's
// (i)). The Map group has
// Radius and the Detailed map row with MapFetchButton and MapFetchNotes. The My station Station
// group starts with where the position comes from (gps/source) and shows the place only for Fixed;
// the Beacon group has the Beacon choice, for a moving station Travelling, and for a fixed one the
// radios' antenna (SettingsAntenna). Notifications
// group: SettingsNotify. The Internet group has its two tickboxes, which cannot be ticked until the
// call is set, and a status row. The Web page group has the access key with a New key button, the PhoneCode and
// the certificate (SettingsHttps).
// The Encrypted messages group appears only while the daemon runs with --encryption. The Update check group has the
// switch of the project's server (lib/projectserver.ts), which asks before it goes off, and, while it is on, Check now; while it is off that row is the
// project's e-mail address and Download logs.
import SettingsNotify from "@/components/SettingsNotify.vue";
import TwoWords from "@/components/TwoWords.vue";
import ConfirmRow from "@/components/ConfirmRow.vue";
import MapFetchButton from "@/components/MapFetchButton.vue";
import MapFetchNotes from "@/components/MapFetchNotes.vue";
import ActionRow from "@/components/ActionRow.vue";
import DownloadLogs from "@/components/DownloadLogs.vue";
import IgateFilterRow from "@/components/IgateFilterRow.vue";
import IgateStatus from "@/components/IgateStatus.vue";
import UpdateRow from "@/components/UpdateRow.vue";
import { internetStations } from "@/lib/igatestatus";
import InfoTip from "@/components/InfoTip.vue";
import LanguageField from "@/components/LanguageField.vue";
import SettingsField from "@/components/SettingsField.vue";
import SettingsAntenna from "@/components/SettingsAntenna.vue";
import SettingsLocation from "@/components/SettingsLocation.vue";
import SettingsBox from "@/components/SettingsBox.vue";
import SettingsAbout from "@/components/SettingsAbout.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import SettingsHelp from "@/components/SettingsHelp.vue";
import SettingsHttps from "@/components/SettingsHttps.vue";
import SettingsLayer from "@/components/SettingsLayer.vue";
import SettingsPort from "@/components/SettingsPort.vue";
import PhoneRows from "@/components/PhoneRows.vue";
import SymbolField from "@/components/SymbolField.vue";
import SettingsRadio from "@/components/SettingsRadio.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { KEY_KEY, useNewKey } from "@/composables/useNewKey";
import { useSure } from "@/composables/useSure";
import { useUpdateCheck } from "@/composables/useUpdateCheck";
import { useSettingsForm } from "@/composables/useSettingsForm";
import type { Picked } from "@/composables/usePositionPick";
import { disabledByValues } from "@/lib/beaconoff";
import { degreesText, roundPlace, wrapLongitude } from "@/lib/setup";
import { portsAsks } from "@/lib/radios";
import { isMoving } from "@/lib/gpsstatus";
import { SUBGROUPS, fieldFor, igateOn, shownByValues, storedFor, valueFor, type Scope } from "@/lib/settings";
import { layerKey } from "@/lib/layersettings";
import { ABOVE_THE_GROUPS } from "@/lib/topsettings";
import { boxedKey, inputId, radioFieldOf, shownByRadios, shownFor } from "@/lib/settingsradio";
import { useRadios } from "@/composables/useRadios";
import { holderOf } from "@/lib/portchoice";
import { keyLink } from "@/lib/access";
import { PROJECT_MAIL, PROJECT_MAIL_LINK, SERVER_KEY, serverOff } from "@/lib/projectserver";
import { statusSource } from "@/lib/status";
import { settingLimit } from "@/lib/textlimit";
import { computed, watch } from "vue";

const props = withDefaults(defineProps<{ scope?: Scope; picking?: boolean; picked?: Picked | null }>(), {
  scope: "settings",
  picking: false,
  picked: null,
});
const emit = defineEmits<{ setup: []; update: []; notes: []; pickPosition: [] }>();

const { config, lastError, send, settings, updateResult, map, ports, say, igate, stations, keys, connection, install } =
  useDaemonContext();
// New key asks twice: stations holding the old key must be sent the new one.
const newMessageKey = useSure<string>();
const encryption = __ENCRYPTION__;
const { draft, errors } = settings;
const form = useSettingsForm(config, settings, props.scope);
const { groups, question, defaults } = form;
const updateCheck = useUpdateCheck(updateResult, lastError, send, connection);
const newKey = useNewKey();
const RADIUS_KEY = "map/radius_km";
const SYMBOL_TABLE = "station/symbol_table";
const SYMBOL_CODE = "station/symbol_code";
const GPS_DEVICE = "gps/device";
const info = (key: string) => fieldFor(key, draft);
/**
 * A field the My station tab greys out while the beacon is Off (shown with its value, not
 * changeable).
 */
const greyed = (key: string): boolean =>
  (props.scope === "beacon" &&
    disabledByValues(key, draft, radios.enabled.value.length > 0 && radios.senders.value.length === 0)) ||
  (key.startsWith("igate/") && key !== "igate/show_gated" && call.value === "");
/**
 * The network is let in and the daemon has made a key (what is in force, not the switch being
 * changed).
 */
const network = computed(
  () => config.value?.values["web/network"] === "true" && (config.value.values[KEY_KEY] ?? "") !== "",
);
/**
 * What the phone code holds: the page's first address for other devices (the one on the network,
 * else the .local name) with the access key in force.
 */
const phoneLink = computed(() => keyLink(config.value?.urls[0] ?? "", config.value?.values[KEY_KEY] ?? ""));
/** Our call in force: APRS-IS is logged in to as it, and the Internet group's ticks need it. */
const call = computed(() => (config.value?.values["station/call"] ?? "").trim());
// the answers of the buttons (Test, New key) are said in the toast so that nothing moves; the
// answer of Check now is in its row
for (const answer of [newKey.result]) watch(answer, (result) => result && say(result.text));
const shown = (keys: readonly string[]) =>
  keys.filter(
    (key) =>
      key !== SYMBOL_CODE &&
      !(key === "station/lon" && props.scope === "beacon") &&
      !(key === "web/network" && install.value?.kind === "container") &&
      shownFor(key, network.value) &&
      shownByRadios(key, radios.all.value) &&
      shownByValues(key, draft),
  );
const radios = useRadios();
/**
 * The GPS receiver's Refresh asks for the ports by the radios that have sound cards, so that their
 * boxes keep their cards.
 */
const askPorts = () => portsAsks(radios.all.value.map((radio) => radio.row)).forEach((ask) => send(ask));
/** Who holds a port, for the GPS receiver's: a radio by its name. */
const gpsHolder = holderOf(0, (id) => radios.byId(id)?.name);
/** The symbol is one field, which sets the table and the code. */
const symbol = computed(() => `${draft[SYMBOL_TABLE] ?? ""}${draft[SYMBOL_CODE] ?? ""}`);
function editSymbol(text: string): void {
  settings.edit(SYMBOL_TABLE, text.slice(0, 1));
  settings.edit(SYMBOL_CODE, text.slice(1, 2));
}
// a place picked on the map (Choose on map) is our latitude and longitude, sent together
watch(
  () => props.picked,
  (at) => {
    if (!at) return;
    settings.change({
      "station/lat": degreesText(roundPlace(at.lat)),
      "station/lon": degreesText(wrapLongitude(at.lon)),
    });
  },
);
/** Only the Settings tab folds its groups. */
const folds = props.scope === "settings";
/**
 * A group opens by itself when the person must see it: a complaint about one of its fields, or a
 * question about one.
 */
const needsLook = (groupKeys: readonly string[]): boolean =>
  groupKeys.some((key) => (errors[key] ?? "") !== "" || question.value?.key === key);
/** A key of a box the Radio group shows: of a radio that is there and not removed. */
const inBox = (key: string): boolean => {
  const id = radioFieldOf(key)?.id;
  return boxedKey(key) && id !== undefined && radios.byId(id)?.removed === false;
};
/** The fields that open a group: the Radio group's are its own and its boxes'. */
const lookKeys = (group: { id: string; keys: readonly string[] }): readonly string[] =>
  group.id === "serial"
    ? [...group.keys, ...[...Object.keys(errors), question.value?.key ?? ""].filter(inBox)]
    : group.keys;
const fallback = (key: string) => defaults.value[key] ?? "";
/**
 * The keys of a group in boxes: a key with its own heading (the daemon's alert) starts a box with a
 * legend that runs to the end of the group; earlier keys are in no box.
 */
function boxesOf(keys: readonly string[]) {
  const boxes: { id: string; sub: (typeof SUBGROUPS)[string] | null; keys: string[] }[] = [];
  for (const key of keys) {
    const sub = SUBGROUPS[key] ?? null;
    if (sub !== null || boxes.length === 0) boxes.push({ id: key, sub, keys: [key] });
    else boxes[boxes.length - 1]?.keys.push(key);
  }
  return boxes;
}
/** A typed field follows the typing; a choice is made by `choose`. */
function typed(key: string, text: string): void {
  if (!["bool", "choice"].includes(info(key).kind ?? "")) settings.edit(key, text);
}
</script>

<template>
  <form v-if="config" class="settings" :class="{ mystation: scope === 'beacon' }" novalidate @submit.prevent>
    <LanguageField v-if="scope === 'settings'" />
    <SettingsField
      v-for="key in scope === 'settings' ? ABOVE_THE_GROUPS : []"
      :id="inputId(key)"
      :key="key"
      :info="info(key)"
      :model-value="valueFor(key, draft)"
      :fallback="fallback(key)"
      :error="errors[key] ?? ''"
      :changed="form.changed(key)"
      :apply="true"
      @update:model-value="typed(key, $event)"
      @choose="form.choose({ [key]: $event })"
      @commit="form.finish(key, $event)"
      @cancel="settings.cancel(key)"
    />
    <p v-if="scope === 'settings'" class="settings-setup">
      <button class="linkbutton setup-open" type="button" @click="emit('setup')">
        {{ t("settings.setup_again") }}
      </button>
    </p>
    <span class="sr-only" role="status" aria-live="polite"
      ><span :key="settings.announcement.value.n">{{ settings.announcement.value.text }}</span></span
    >
    <SettingsGroup
      v-for="(group, index) in groups"
      :id="group.id"
      :key="group.id"
      :title="group.title"
      :fold="folds"
      :show="needsLook(lookKeys(group))"
    >
      <template v-if="index === 0 && $slots.legend" #legend><slot name="legend"></slot></template>
      <SettingsRadio v-if="group.id === 'serial'" :settings="settings" :form="form" :defaults="defaults" />
      <SettingsBox
        v-for="box in boxesOf(group.id === 'serial' || group.id === 'notifications' ? [] : shown(group.keys))"
        :key="box.id"
        :title="box.sub?.text"
        :hover="box.sub?.title"
      >
        <template v-if="box.sub && box.sub.tip.length > 0" #legend>
          <InfoTip :label="box.sub.tipLabel" :picture="box.sub.picture">
            <span v-for="line in box.sub.tip" :key="line" class="info-line">{{ line }}</span>
          </InfoTip>
        </template>
        <template v-for="key in box.keys" :key="key">
          <SettingsLocation
            v-if="key === 'station/lat'"
            :draft="draft"
            :current="{ lat: config.values['station/lat'] ?? '', lon: config.values['station/lon'] ?? '' }"
            :errors="errors"
            :changed="form.changed"
            :picking="picking"
            @type="settings.edit"
            @commit="form.finish"
            @cancel="settings.cancel"
            @pick="emit('pickPosition')"
          />
          <SymbolField
            v-else-if="key === SYMBOL_TABLE"
            id="set-station-symbol"
            :symbol="symbol"
            :changed="form.changed(SYMBOL_TABLE) || form.changed(SYMBOL_CODE)"
            @update:symbol="editSymbol"
            @commit="settings.commit([SYMBOL_TABLE, SYMBOL_CODE], true)"
          />
          <SettingsPort
            v-else-if="key === GPS_DEVICE"
            :id="inputId(key)"
            :info="info(key)"
            :model-value="draft[key] ?? ''"
            found=""
            :unset="true"
            :ports="ports"
            :holder="gpsHolder"
            :error="errors[key] ?? ''"
            :changed="form.changed(key)"
            @update:model-value="settings.edit(key, $event)"
            @choose="form.choose({ [key]: $event })"
            @commit="form.finish(key, $event)"
            @cancel="settings.cancel(key)"
            @refresh="askPorts"
          />
          <SettingsLayer v-else-if="layerKey(key)" :id="inputId(key)" :field-key="key" :form="form" />
          <SettingsField
            v-else
            :id="inputId(key)"
            :info="info(key)"
            :model-value="key === 'status/source' ? statusSource(draft) : valueFor(key, draft)"
            :fallback="fallback(key)"
            :error="errors[key] ?? ''"
            :changed="form.changed(key)"
            :apply="true"
            :disabled="greyed(key)"
            :count="settingLimit(key, draft)"
            @update:model-value="typed(key, $event)"
            @choose="form.choose({ [key]: storedFor(key, draft, $event) })"
            @commit="form.finish(key, $event)"
            @cancel="settings.cancel(key)"
          >
            <template v-if="key === KEY_KEY" #after>
              <button
                class="btn"
                :class="{ danger: newKey.armed.value }"
                type="button"
                :disabled="newKey.running.value"
                @click="newKey.press"
              >
                <TwoWords :second="newKey.armed.value">
                  <template #first>{{ t("settings.new_key") }}</template>
                  <template #second>{{ t("settings.new_key_sure") }}</template>
                </TwoWords>
              </button>
            </template>
          </SettingsField>
          <ActionRow
            v-if="key === RADIUS_KEY && map"
            id="set-map-fetch"
            :label="t('settings.map.detail_label')"
            :tip-label="t('settings.map.tip_label')"
          >
            <MapFetchButton id="set-map-fetch" :map="map" :stale="settings.saving.value" :send="send" />
            <template #tip
              ><span class="info-line">{{ t("settings.map.tip1") }}</span></template
            >
            <template #notes><MapFetchNotes :map="map" /></template>
          </ActionRow>
          <ConfirmRow
            v-if="question?.key === key"
            :message="question.message"
            @yes="form.answer(true)"
            @cancel="form.answer(false)"
          />
          <slot name="after" :field-key="key" :draft="draft"></slot>
          <PhoneRows v-if="key === KEY_KEY && phoneLink" :link="phoneLink" :say="say" />
          <SettingsHttps v-if="key === KEY_KEY" :https="config.https" />
        </template>
      </SettingsBox>
      <IgateFilterRow v-if="group.id === 'igate' && call !== ''" />
      <IgateStatus
        v-if="group.id === 'igate' && call !== '' && igate"
        :class="{ 'field-room': !igateOn(draft) }"
        :inert="!igateOn(draft) || undefined"
        :aria-hidden="!igateOn(draft) || undefined"
        :igate="igate"
        :values="config.values"
        :stations="internetStations(stations.values())"
      />

      <SettingsAntenna
        v-if="scope === 'beacon' && group.id === 'beacon' && !isMoving(draft)"
        :settings="settings"
        :form="form"
        :defaults="defaults"
        :disabled="greyed"
      />
      <SettingsNotify v-if="group.id === 'notifications'" :settings="settings" :form="form" :defaults="defaults" />
    </SettingsGroup>
    <SettingsGroup
      v-if="encryption && scope === 'settings' && keys.on.value"
      id="encrypt"
      class="encrypt"
      :title="t('settings.group.encrypt')"
    >
      <ActionRow
        id="set-message-key"
        :label="t('settings.encrypt.key_label')"
        :tip-label="t('settings.encrypt.tip_label')"
        picture="encrypt"
      >
        <input id="set-message-key" class="input mono" type="text" readonly :value="keys.own.value" />
        <button
          class="btn"
          :class="{ danger: newMessageKey.armed.value === 'key' }"
          type="button"
          @click="newMessageKey.press('key', () => keys.renew())"
        >
          <TwoWords :second="newMessageKey.armed.value === 'key'">
            <template #first>{{ t("settings.new_key") }}</template>
            <template #second>{{ t("settings.new_key_sure") }}</template>
          </TwoWords>
        </button>
        <template #tip>
          <span class="info-line">{{ t("settings.encrypt.tip1") }}</span>
          <span class="info-line">{{ t("settings.encrypt.tip2") }}</span>
        </template>
      </ActionRow>
    </SettingsGroup>
    <SettingsGroup v-if="scope === 'settings'" id="update" class="update-check" :title="t('settings.update.group')">
      <template v-if="SERVER_KEY in config.values">
        <SettingsField
          :id="inputId(SERVER_KEY)"
          :info="info(SERVER_KEY)"
          :model-value="valueFor(SERVER_KEY, draft)"
          :fallback="fallback(SERVER_KEY)"
          :error="errors[SERVER_KEY] ?? ''"
          :changed="form.changed(SERVER_KEY)"
          :apply="true"
          @choose="form.choose({ [SERVER_KEY]: $event })"
          @cancel="settings.cancel(SERVER_KEY)"
        />
        <ConfirmRow
          v-if="question?.key === SERVER_KEY"
          :message="question.message"
          @yes="form.answer(true)"
          @cancel="form.answer(false)"
        />
      </template>
      <UpdateRow
        v-if="!serverOff(config)"
        :running="updateCheck.running.value"
        :outcome="updateCheck.outcome.value"
        @check="updateCheck.check"
        @update="emit('update')"
        @notes="emit('notes')"
      />
      <ActionRow v-else id="set-help-logs" :label="t('settings.help.label')">
        <a class="btn" :href="PROJECT_MAIL_LINK">{{ PROJECT_MAIL }}</a>
        <DownloadLogs />
      </ActionRow>
    </SettingsGroup>
    <SettingsHelp v-if="scope === 'settings'" />
    <SettingsAbout v-if="scope === 'settings'" />
  </form>
  <p v-else class="empty">{{ t("settings.no_word") }}</p>
</template>
