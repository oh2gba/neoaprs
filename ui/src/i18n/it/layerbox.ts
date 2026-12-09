import type { layerbox as en } from "@/i18n/en/layerbox";
import type { Message } from "@/i18n/message";

export const layerbox: Readonly<Record<keyof typeof en, Message>> = {
  "layers.box.button": "Livelli",
  "layers.box.tracks": "Tracce",
  "layers.box.aloha": "Cerchio ALOHA",
  "layers.box.grid": "Griglia locator",
  "layers.box.daynight": "Giorno e notte",
  "layers.box.satellites": "Satelliti",
  "layers.box.fireworks": "Fuochi d’artificio",
  "layers.box.heard_on": "Stazioni ricevute su",
  "layers.box.internet": "Internet",
  "layers.box.kinds": "Tipi",
  "layers.box.kind.mobile": "Mobili",
  "layers.box.kind.fixed": "Fisse",
  "layers.box.kind.weather": "Meteo",
  "layers.box.kind.digis": "Digipeater",
  "layers.box.map": "Mappa",
  "layers.box.look.standard": "Normale",
  "layers.box.look.quiet": "Discreta",
  "layers.box.look.grey": "Grigia",
  "layers.box.look.contrast": "Contrasto",
  "layers.box.look.street": "Stradale",
  "layers.box.look.satellite": "Foto aerea",
};
