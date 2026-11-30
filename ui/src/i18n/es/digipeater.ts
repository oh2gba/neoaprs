import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateways.title": "Pasarelas",
  "digipeater.gateways.add_label": "Nueva pasarela",
  "digipeater.gateways.first": "Primera radio",
  "digipeater.gateways.second": "Segunda radio",
  "digipeater.gateways.add": "Añadir",
  "digipeater.gateways.remove": "Quitar la pasarela entre {first} y {second}",
  "digipeater.sender_path": "Ruta para un remitente",
  "digipeater.wide.caution": "Amplio es para una estación con muy buen alcance: una antena alta y una vista amplia.",
  "digipeater.wide.keep": "Mantener Amplio",
  "digipeater.wide.back": "Volver a Relleno",
  "digipeater.log.title": "Repetidos y pasados",
  "digipeater.log.card_label": "Tarjeta de repetidos y pasados",
  "digipeater.log.empty": "Aún no se ha repetido ni pasado nada.",
  "digipeater.log.time": "Hora",
  "digipeater.log.source": "Estación",
  "digipeater.log.what": "Tipo",
  "digipeater.log.radios": "Radios",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Acuse",
  "digipeater.what.reject": "Rechazo",
  "digipeater.what.bulletin": "Boletín",
  "digipeater.log.path_in": "Ruta recibida",
  "digipeater.log.path_out": "Ruta enviada",
  "digipeater.reason.trapped": "Su ruta pedía {hops} saltos: reenviado una vez, el resto agotado",
  "digipeater.reason.internet": "No reenviado: vino de Internet",
  "digipeater.reason.duplicate": "No reenviado: el mismo paquete estuvo en el aire hace {sec} s",
  "digipeater.reason.position_soon":
    "No reenviado: su última posición salió hace {minutes} min ({every} min entre posiciones)",
  "digipeater.reason.position_still":
    "No reenviado: no se ha movido {distance} y su última posición salió hace {minutes} min ({every} min para una estación quieta)",
  "digipeater.reason.kind_soon_weather":
    "No reenviado: su último informe meteorológico salió hace {minutes} min ({every} min entre ellos)",
  "digipeater.reason.kind_soon_status":
    "No reenviado: su último estado salió hace {minutes} min ({every} min entre ellos)",
  "digipeater.reason.kind_soon_telemetry":
    "No reenviado: su última telemetría salió hace {minutes} min ({every} min entre ellas)",
  "digipeater.reason.kind_soon_object": "No reenviado: este objeto salió hace {minutes} min ({every} min entre ellos)",
  "digipeater.reason.kind_soon_item": "No reenviado: este ítem salió hace {minutes} min ({every} min entre ellos)",
  "digipeater.reason.kind_soon_other":
    "No reenviado: su último paquete de este tipo salió hace {minutes} min ({every} min entre ellos)",
  "digipeater.reason.not_sent": "No reenviado",
  "digipeater.reason.station_full": "No reenviado: {call} ya tuvo su parte por ahora",
  "digipeater.reason.unreadable": "No reenviado: no se pudo leer",
  "digipeater.reason.query": "No reenviado: una consulta la responde la estación que la oye",
  "digipeater.reason.for_us": "No reenviado: un mensaje para esta estación",
  "digipeater.reason.burst": "No reenviado: la radio había enviado el máximo de una ráfaga",
  "digipeater.reason.budget": "No reenviado: la radio había reenviado el máximo en 5 minutos",
  "digipeater.reason.repeats": "No reenviado: la radio había repetido el máximo en 5 minutos",
  "digipeater.reason.share": "No reenviado: la parte de mensajes o acuses de la estación en 5 minutos ya salió",
  "digipeater.reason.floor":
    "No reenviado: un paquete de la estación que no es mensaje salió dentro del mínimo de la radio",
  "digipeater.reason.too_long": "No reenviado: {bytes} bytes, la radio lleva {most}",
  "digipeater.reason.busy":
    "No reenviado: la radio estuvo transmitiendo u ocupada demasiado tiempo, u otra trama esperaba",
  "digipeater.reason.displaced": "No reenviado: una trama de una pasarela ocupó su lugar",
  "digipeater.reason.heard_again": "No reenviado: se oyó primero la copia de otra estación",
};
