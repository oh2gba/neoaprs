import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateway.title": "Pasarela",
  "digipeater.state.off": "desactivado",
  "digipeater.gateway.radios": "Radios",
  "digipeater.gateway.none": "Ninguna",
  "digipeater.gateways.first": "Primera radio",
  "digipeater.gateways.second": "Segunda radio",
  "digipeater.wide.caution": "WIDE es para una estación con muy buen alcance: una antena alta y una vista amplia.",
  "digipeater.wide.keep": "Mantener WIDE",
  "digipeater.wide.back": "Volver a Fill-in",
  "digipeater.explain.digipeater.title": "El digipeater",
  "digipeater.explain.digipeater.line1":
    "Un digipeater oye un paquete y lo retransmite, para que llegue a estaciones más lejanas.",
  "digipeater.explain.digipeater.line2":
    "Retransmite un paquete una sola vez, y solo cuando su ruta pide un digipeater.",
  "digipeater.explain.digipeater.picture":
    "Q1ABC envía con WIDE1-1; tu estación {call} lo oye y lo retransmite hacia Q1CLB, más lejos.",
  "digipeater.log.title": "Repetidos y pasados",
  "digipeater.log.card_label": "Tarjeta de repetidos y pasados",
  "digipeater.log.empty": "Aún no se ha repetido ni pasado nada.",
  "digipeater.log.time": "Hora",
  "digipeater.log.source": "Estación",
  "digipeater.log.what": "Tipo",
  "digipeater.log.radios": "Radios",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Confirmación",
  "digipeater.what.reject": "Rechazo",
  "digipeater.what.bulletin": "Boletín",
  "digipeater.log.path_in": "Ruta recibida",
  "digipeater.log.path_out": "Ruta enviada",
  "digipeater.reason.trapped":
    "Su ruta pedía {hops} saltos: reenviado una vez, sin saltos restantes para la siguiente estación",
  "digipeater.reason.internet": "No reenviado: vino de Internet",
  "digipeater.reason.duplicate": "No reenviado: el mismo paquete se oyó o se envió hace {sec} s",
  "digipeater.reason.position_soon": "No reenviado: su posición se reenvió hace {minutes} min (una cada {every} min)",
  "digipeater.reason.position_still":
    "No reenviado: se movió menos de {distance} y su posición se reenvió hace {minutes} min (una cada {every} min mientras está quieta)",
  "digipeater.reason.kind_soon_weather":
    "No reenviado: su informe meteorológico se reenvió hace {minutes} min (uno cada {every} min)",
  "digipeater.reason.kind_soon_status": "No reenviado: su estado se reenvió hace {minutes} min (uno cada {every} min)",
  "digipeater.reason.kind_soon_telemetry":
    "No reenviado: su telemetría se reenvió hace {minutes} min (una cada {every} min)",
  "digipeater.reason.kind_soon_object":
    "No reenviado: este objeto se reenvió hace {minutes} min (uno cada {every} min)",
  "digipeater.reason.kind_soon_item": "No reenviado: este ítem se reenvió hace {minutes} min (uno cada {every} min)",
  "digipeater.reason.kind_soon_other":
    "No reenviado: un paquete de este tipo de la estación se reenvió hace {minutes} min (uno cada {every} min)",
  "digipeater.reason.not_sent": "No reenviado",
  "digipeater.reason.station_full": "No reenviado: ya se reenviaron bastantes paquetes de {call} por ahora",
  "digipeater.reason.unreadable": "No reenviado: no se pudo leer",
  "digipeater.reason.query": "No reenviado: es una consulta",
  "digipeater.reason.for_us": "No reenviado: el mensaje era para esta estación",
  "digipeater.reason.burst": "No reenviado: la radio acababa de enviar varios paquetes seguidos",
  "digipeater.reason.budget": "No reenviado: la radio ya había reenviado bastantes paquetes en los últimos 5 minutos",
  "digipeater.reason.repeats": "No reenviado: la radio ya había repetido bastantes paquetes en los últimos 5 minutos",
  "digipeater.reason.share":
    "No reenviado: ya se reenviaron bastantes mensajes o confirmaciones de esta estación en los últimos 5 minutos",
  "digipeater.reason.floor": "No reenviado: hace poco se reenvió otro paquete de esta estación",
  "digipeater.reason.too_long": "No reenviado: el paquete tiene {bytes} bytes, la radio admite {most} como máximo",
  "digipeater.reason.busy": "No reenviado: la radio no pudo enviarlo a tiempo, u otro paquete ya la esperaba",
  "digipeater.reason.displaced": "No reenviado: un paquete de una pasarela salió en su lugar",
  "digipeater.reason.heard_again": "No reenviado: otra estación lo reenvió primero",
};
