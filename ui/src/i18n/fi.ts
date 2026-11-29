// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { Catalogue } from "@/i18n/catalogue";
import { beacon } from "@/i18n/fi/beacon";
import { bulletins } from "@/i18n/fi/bulletins";
import { digipeater } from "@/i18n/fi/digipeater";
import { email } from "@/i18n/fi/email";
import { errors } from "@/i18n/fi/errors";
import { help } from "@/i18n/fi/help";
import { layerbox } from "@/i18n/fi/layerbox";
import { layers } from "@/i18n/fi/layers";
import { layersettings } from "@/i18n/fi/layersettings";
import { layertraffic } from "@/i18n/fi/layertraffic";
import { map } from "@/i18n/fi/map";
import { stats } from "@/i18n/fi/stats";
import { messages } from "@/i18n/fi/messages";
import { nearby } from "@/i18n/fi/nearby";
import { objects } from "@/i18n/fi/objects";
import { packets } from "@/i18n/fi/packets";
import { phone } from "@/i18n/fi/phone";
import { radio } from "@/i18n/fi/radio";
import { settings } from "@/i18n/fi/settings";
import { setup } from "@/i18n/fi/setup";
import { shell } from "@/i18n/fi/shell";
import { skeds } from "@/i18n/fi/skeds";
import { stations } from "@/i18n/fi/stations";
import { symbols } from "@/i18n/fi/symbols";
import { time } from "@/i18n/fi/time";
import { weather } from "@/i18n/fi/weather";

export const fi: Catalogue = {
  ...shell,
  ...time,
  ...errors,
  ...messages,
  ...email,
  ...bulletins,
  ...skeds,
  ...objects,
  ...stations,
  ...nearby,
  ...map,
  ...layers,
  ...layerbox,
  ...layertraffic,
  ...stats,
  ...packets,
  ...digipeater,
  ...weather,
  ...symbols,
  ...radio,
  ...settings,
  ...layersettings,
  ...phone,
  ...beacon,
  ...setup,
  ...help,
};
