<script setup lang="ts">
// The page layout: header, map and the side panel. The shared state (daemon, `send`, settings,
// guide, panel) is in `useAppShell`; panes take page-wide state from the context and their own
// rows as props. A daemon of another protocol shows `VersionMismatch` instead.
import AppHeader from "@/components/AppHeader.vue";
import BeaconPane from "@/components/BeaconPane.vue";
import BulletinsPane from "@/components/BulletinsPane.vue";
import DigiLogCard from "@/components/DigiLogCard.vue";
import DigipeaterPane from "@/components/DigipeaterPane.vue";
import EmailPane from "@/components/EmailPane.vue";
import MapPickBar from "@/components/MapPickBar.vue";
import MessagesPane from "@/components/MessagesPane.vue";
import NearbyPane from "@/components/NearbyPane.vue";
import ObjectsPane from "@/components/ObjectsPane.vue";
import PacketsCard from "@/components/PacketsCard.vue";
import PacketsLog from "@/components/PacketsLog.vue";
import SettingsForm from "@/components/SettingsForm.vue";
import SetupGuide from "@/components/SetupGuide.vue";
import SidePanel from "@/components/SidePanel.vue";
import StationCards from "@/components/StationCards.vue";
import StationMap from "@/components/StationMap.vue";
import MonitorCard from "@/components/MonitorCard.vue";
import ChatCard from "@/components/ChatCard.vue";
import StatsCard from "@/components/StatsCard.vue";
import StationsTable from "@/components/StationsTable.vue";
import FindRadioToast from "@/components/FindRadioToast.vue";
import ToastBar from "@/components/ToastBar.vue";
import { openSetting } from "@/composables/useOpenSetting";
import type { PillTarget } from "@/lib/pills";
import { refusedAtField } from "@/lib/settinglinks";
import UpdateDialog from "@/components/UpdateDialog.vue";
import VersionMismatch from "@/components/VersionMismatch.vue";
import WhatsNewLine from "@/components/WhatsNewLine.vue";
import { useAppShell } from "@/composables/useAppShell";
import { cqRadio } from "@/lib/chats";
import { threadOf } from "@/lib/messages";
import type { MapCard } from "@/composables/useMapMenu";

const {
  daemon,
  call,
  pills,
  rxSwitch,
  setTransmit,
  unread,
  openUnread,
  updateOpen,
  newer,
  whatsNew,
  talk,
  cq,
  mail,
  board,
  objects,
  picks,
  layout,
  cards,
  statsOpen,
  packetsOpen,
  monitorOpen,
  repeatingOpen,
  statsShown,
  packetsShown,
  monitorShown,
  repeatingShown,
  chatRight,
  mapwrap,
  replayOpen,
  guide,
  panel,
  notice,
  findRadio,
  stationActions,
  openNeo,
  help,
  chatCards,
} = useAppShell();

/** Where a header mark leads: the update window (Update), or a setting. */
const goTo = (target: PillTarget, control: string): void => {
  if (target === "update") updateOpen.value = true;
  else openSetting(panel, target, control);
};
const cardsOpen = { stats: statsOpen, packets: packetsOpen, monitor: monitorOpen, repeating: repeatingOpen };
const openCard = (name: MapCard): void => void (cardsOpen[name].value = true);
const { send, ownObjects, ownBulletins, bulletins, packets, lastError, mismatch } = daemon;
const { stationPick, pickingTab } = picks;
const { selected, focus } = cards;
const retry = (id: number): boolean => send({ cmd: "message_retry", id });
const cancel = (id: number): boolean => send({ cmd: "message_cancel", id });
const deleteMessage = (id: number): boolean => send({ cmd: "message_delete", id });
</script>

<template>
  <VersionMismatch v-if="mismatch" :mismatch="mismatch" />
  <div v-else class="app" :class="layout.rootClass.value">
    <AppHeader
      :call="call"
      :unread="unread"
      :pills="pills"
      :rx="rxSwitch"
      :help="help"
      @messages="openUnread"
      @setup="guide.show()"
      @open="goTo"
      @transmit="setTransmit"
      @neo="openNeo"
      @dial="(radio, hz) => send({ cmd: 'radio_dial', radio, hz })"
      @timetable="(radio) => send({ cmd: 'set_config', values: { [`radio/${radio}/timetable_on`]: 'true' } })"
      @send="(radio, what) => send({ cmd: what === 'beacon' ? 'beacon_now' : 'status_now', radio })"
    />
    <UpdateDialog
      v-if="updateOpen && newer"
      :version="newer"
      :movable="!layout.phone.value"
      @close="updateOpen = false"
    />
    <UpdateDialog
      v-else-if="whatsNew.open.value"
      notes-only
      :movable="!layout.phone.value"
      :version="whatsNew.open.value.version"
      :since="whatsNew.open.value.since"
      @close="whatsNew.close"
    />
    <main class="main">
      <div ref="mapwrap" class="mapwrap">
        <StationMap
          :selected="cards.mapSelected.value"
          :others="cards.mapOthers.value"
          :focus="focus"
          :picking="guide.picking || objects.picking || stationPick.picking.value"
          :pin="guide.open ? guide.pin : objects.pin"
          :replay="replayOpen"
          @select="cards.onMarker"
          @pick="picks.onPick"
          @move="objects.move"
          @download="panel.show('settings')"
          @card="openCard"
          @replay="(open) => (replayOpen = open)"
        />
        <StatsCard v-if="statsShown" :packets="packets" :movable="!layout.phone.value" @close="statsOpen = false" />
        <PacketsCard
          v-if="packetsShown"
          :packets="packets"
          :movable="!layout.phone.value"
          @close="packetsOpen = false"
        />
        <MonitorCard v-if="monitorShown" :movable="!layout.phone.value" @close="monitorOpen = false" />
        <ChatCard
          v-for="chat in chatCards"
          :id="chat.id"
          :key="chat.id"
          :card-slot="chat.slot"
          :thread="threadOf(daemon.messages.values(), chat.id)"
          :cq-lines="cq.linesOf(cqRadio(chat.id) ?? 0)"
          :cq-name="cq.entries.value.find((entry) => entry.id === chat.id)?.radio ?? null"
          :movable="!layout.phone.value"
          :right="chatRight"
          @close="talk.closeCard(chat.id)"
          @send="
            (to, text, locked) =>
              send(locked ? { cmd: 'send_message', to, text, locked } : { cmd: 'send_message', to, text })
          "
          @send-cq="(radio, text) => send({ cmd: 'send_message', to: 'CQ', text, radio })"
          @retry="retry"
          @cancel="cancel"
          @delete="deleteMessage"
        />
        <DigiLogCard v-if="repeatingShown" :movable="!layout.phone.value" @close="repeatingOpen = false" />
        <SetupGuide />
        <MapPickBar v-if="layout.phone.value && pickingTab" @cancel="picks.cancel" />
        <StationCards
          v-model:places="cards.places.value"
          :rows="cards.rows.value"
          :pinned="cards.pinned.value"
          :size="layout.size.value"
          @close="cards.close"
          @close-all="cards.closeAll"
          @pin="cards.pin"
          @message-all="talk.openGroup"
          @overflow="cards.closeOldest"
          @weather="(call, hours) => send({ cmd: 'weather_series', call, hours })"
          @forget="cards.forget"
          @edit="objects.edit"
          @kill="objects.kill"
          @message="talk.writeTo"
        />
      </div>
      <SidePanel
        v-model:tab="panel.tab.value"
        v-model:collapsed="panel.collapsed.value"
        v-model:width="panel.width.value"
        :size="layout.size.value"
        :view="layout.showing.value"
        :badges="{
          messages: talk.unread.value,
          email: mail.unread.value,
          bulletins: board.fresh.value,
        }"
        @update:view="layout.view.value = $event"
      >
        <template #stations>
          <StationsTable
            :selected="selected"
            :others="cards.others.value"
            @select="cards.onRow"
            @message="talk.writeTo"
            @forget="cards.forget"
            @ask="stationActions.ask"
            @copy="stationActions.copy"
          />
        </template>
        <template #nearby>
          <NearbyPane :selected="selected" :others="cards.others.value" @select="cards.onRow" />
        </template>
        <template #packets>
          <PacketsLog :packets="packets" />
        </template>
        <template #digipeater>
          <DigipeaterPane />
        </template>
        <template #messages>
          <MessagesPane
            :conversations="talk.list.value"
            :selected="talk.selected.value"
            :thread="talk.thread.value"
            :show-overheard="talk.showOverheard.value"
            :overheard-hidden="talk.overheardHidden.value"
            :group="talk.group.value"
            :pinned="cq.entries.value"
            :cq-lines="cq.linesOf(cqRadio(talk.selected.value) ?? 0)"
            :cards="!layout.phone.value"
            @to-card="talk.openCard"
            @update:show-overheard="talk.showOverheard.value = $event"
            @update:group="talk.group.value = $event"
            @select="talk.selected.value = $event"
            @delete-conversation="talk.deleteConversation"
            @delete-overheard="talk.deleteOverheard"
            @empty-cq="talk.emptyCq"
            @delete-all="talk.deleteAll"
            @send-cq="(radio, text) => send({ cmd: 'send_message', to: 'CQ', text, radio })"
            @send="talk.sendMessage"
            @send-many="talk.sendMessages"
            @retry="retry"
            @cancel="cancel"
            @delete-message="deleteMessage"
          />
        </template>
        <template #email>
          <EmailPane
            :thread="mail.thread.value"
            :addresses="mail.addresses.value"
            :people="mail.people.value"
            :fresh-after="mail.freshAfter.value"
            @add-person="mail.addPerson"
            @remove-person="mail.removePerson"
            @send="mail.sendMail"
            @forget="mail.forget"
            @get="mail.checkMail"
            @delete="mail.remove"
            @retry="retry"
            @cancel="cancel"
          />
        </template>
        <template #bulletins>
          <BulletinsPane :bulletins="bulletins" :own-bulletins="ownBulletins" />
        </template>
        <template #objects>
          <ObjectsPane :objects="ownObjects" :form="objects" @select="cards.pickFromTable" />
        </template>
        <template #beacon>
          <BeaconPane
            :picking="stationPick.picking.value"
            :picked="stationPick.picked.value"
            @pick-position="stationPick.toggle()"
          />
        </template>
        <template #settings>
          <SettingsForm @setup="guide.show()" @update="updateOpen = true" @notes="whatsNew.show" />
        </template>
      </SidePanel>
    </main>
    <ToastBar :toast="refusedAtField(lastError) ? null : lastError" :notice="notice">
      <template v-if="whatsNew.updatedFrom.value && help === 'neo'" #default>
        <WhatsNewLine :version="daemon.version.value" @open="whatsNew.showUpdate" @dismiss="whatsNew.dismiss" />
      </template>
    </ToastBar>
    <FindRadioToast :find="findRadio" />
  </div>
</template>
