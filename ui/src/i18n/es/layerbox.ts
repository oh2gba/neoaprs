import type { layerbox as en } from "@/i18n/en/layerbox";
import type { Message } from "@/i18n/message";

export const layerbox: Readonly<Record<keyof typeof en, Message>> = {
  "layers.box.button": "Capas",
  "layers.box.tracks": "Recorridos",
  "layers.box.aloha": "Círculo ALOHA",
  "layers.box.grid": "Cuadrícula de locators",
  "layers.box.daynight": "Día y noche",
  "layers.box.satellites": "Satélites",
  "layers.box.fireworks": "Fuegos artificiales",
  "layers.box.heard_on": "Estaciones oídas en",
  "layers.box.internet": "Internet",
  "layers.box.kinds": "Tipos",
  "layers.box.kind.mobile": "Móviles",
  "layers.box.kind.fixed": "Fijas",
  "layers.box.kind.weather": "Meteorológicas",
  "layers.box.kind.digis": "Digipeaters",
  "layers.box.map": "Mapa",
  "layers.box.look.standard": "Estándar",
  "layers.box.look.quiet": "Suave",
  "layers.box.look.grey": "Gris",
  "layers.box.look.contrast": "Contraste",
  "layers.box.look.street": "Callejero",
  "layers.box.look.satellite": "Vista aérea",
};
