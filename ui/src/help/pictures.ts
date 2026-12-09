// The (i) note pictures by name: each is a component drawing one small picture (HelpFrame), so
// InfoTip can show the one a note asks for.
import type { Component } from "vue";
import SsidPicture from "@/help/SsidPicture.vue";
import SymbolPicture from "@/help/SymbolPicture.vue";
import NetworkPicture from "@/help/NetworkPicture.vue";
import AccesskeyPicture from "@/help/AccesskeyPicture.vue";
import RadiusPicture from "@/help/RadiusPicture.vue";
import PositionPicture from "@/help/PositionPicture.vue";
import LogsPicture from "@/help/LogsPicture.vue";
import BeaconOffPicture from "@/help/BeaconOffPicture.vue";
import InternetPicture from "@/help/InternetPicture.vue";
import NotificationsPicture from "@/help/NotificationsPicture.vue";
import EncryptPicture from "@/help/EncryptPicture.vue";
import MercuryPicture from "@/help/MercuryPicture.vue";
import ScopePicture from "@/help/ScopePicture.vue";
import GatedPicture from "@/help/GatedPicture.vue";
import type { PictureName } from "@/help/names";

export const PICTURES: Record<PictureName, Component> = {
  ssid: SsidPicture,
  symbol: SymbolPicture,
  network: NetworkPicture,
  accesskey: AccesskeyPicture,
  radius: RadiusPicture,
  position: PositionPicture,
  logs: LogsPicture,
  beaconoff: BeaconOffPicture,
  internet: InternetPicture,
  notifications: NotificationsPicture,
  encrypt: __ENCRYPTION__ ? EncryptPicture : () => null,
  mercury: MercuryPicture,
  scope: ScopePicture,
  gated: GatedPicture,
};
