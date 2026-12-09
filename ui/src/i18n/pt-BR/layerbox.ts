import type { layerbox as en } from "@/i18n/en/layerbox";
import type { Message } from "@/i18n/message";

export const layerbox: Readonly<Record<keyof typeof en, Message>> = {
  "layers.box.button": "Camadas",
  "layers.box.tracks": "Percursos",
  "layers.box.aloha": "Círculo ALOHA",
  "layers.box.grid": "Quadrícula locator",
  "layers.box.daynight": "Dia e noite",
  "layers.box.satellites": "Satélites",
  "layers.box.fireworks": "Fogos de artifício",
  "layers.box.heard_on": "Estações ouvidas em",
  "layers.box.internet": "Internet",
  "layers.box.kinds": "Tipos",
  "layers.box.kind.mobile": "Móveis",
  "layers.box.kind.fixed": "Fixas",
  "layers.box.kind.weather": "Meteorológicas",
  "layers.box.kind.digis": "Digipeaters",
  "layers.box.map": "Mapa",
  "layers.box.look.standard": "Padrão",
  "layers.box.look.quiet": "Discreto",
  "layers.box.look.grey": "Cinza",
  "layers.box.look.contrast": "Contraste",
  "layers.box.look.street": "Ruas",
  "layers.box.look.satellite": "Vista aérea",
};
