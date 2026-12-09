// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateway.title": "Gateway",
  "digipeater.state.off": "desligado",
  "digipeater.gateway.radios": "Rádios",
  "digipeater.gateway.none": "Nenhum",
  "digipeater.gateways.first": "Primeiro rádio",
  "digipeater.gateways.second": "Segundo rádio",
  "digipeater.wide.caution": "Amplo é para uma estação com alcance muito bom: uma antena alta e uma vista ampla.",
  "digipeater.wide.keep": "Manter Amplo",
  "digipeater.wide.back": "Voltar para Preenchimento",
  "digipeater.explain.digipeater.title": "O digipeater",
  "digipeater.explain.digipeater.line1":
    "Um digipeater recebe um pacote e o retransmite, para que chegue a estações mais distantes.",
  "digipeater.explain.digipeater.line2":
    "Ele retransmite um pacote uma só vez, e só quando o caminho dele pede um digipeater.",
  "digipeater.explain.digipeater.picture":
    "Q1ABC transmite com WIDE1-1; sua estação {call} o recebe e o retransmite para Q1CLB, mais longe.",
  "digipeater.log.title": "Repetidos e passados",
  "digipeater.log.card_label": "Cartão de repetidos e passados",
  "digipeater.log.empty": "Nada repetido ou passado ainda.",
  "digipeater.log.time": "Hora",
  "digipeater.log.source": "Estação",
  "digipeater.log.what": "Tipo",
  "digipeater.log.radios": "Rádios",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Confirmação",
  "digipeater.what.reject": "Recusa",
  "digipeater.what.bulletin": "Boletim",
  "digipeater.log.path_in": "Caminho recebido",
  "digipeater.log.path_out": "Caminho enviado",
  "digipeater.reason.trapped":
    "O caminho pedia {hops} saltos: retransmitido uma vez, sem saltos restantes para a próxima estação",
  "digipeater.reason.internet": "Não retransmitido: veio da Internet",
  "digipeater.reason.duplicate": "Não retransmitido: o mesmo pacote foi ouvido ou enviado há {sec} s",
  "digipeater.reason.position_soon":
    "Não retransmitido: a posição foi retransmitida há {minutes} min (uma a cada {every} min)",
  "digipeater.reason.position_still":
    "Não retransmitido: moveu-se menos de {distance} e a posição foi retransmitida há {minutes} min (uma a cada {every} min enquanto está parada)",
  "digipeater.reason.kind_soon_weather":
    "Não retransmitido: o relatório meteorológico foi retransmitido há {minutes} min (um a cada {every} min)",
  "digipeater.reason.kind_soon_status":
    "Não retransmitido: o status foi retransmitido há {minutes} min (um a cada {every} min)",
  "digipeater.reason.kind_soon_telemetry":
    "Não retransmitido: a telemetria foi retransmitida há {minutes} min (uma a cada {every} min)",
  "digipeater.reason.kind_soon_object":
    "Não retransmitido: este objeto foi retransmitido há {minutes} min (um a cada {every} min)",
  "digipeater.reason.kind_soon_item":
    "Não retransmitido: este item foi retransmitido há {minutes} min (um a cada {every} min)",
  "digipeater.reason.kind_soon_other":
    "Não retransmitido: um pacote deste tipo da estação foi retransmitido há {minutes} min (um a cada {every} min)",
  "digipeater.reason.not_sent": "Não retransmitido",
  "digipeater.reason.station_full":
    "Não retransmitido: já foram retransmitidos pacotes suficientes de {call} por agora",
  "digipeater.reason.unreadable": "Não retransmitido: não pôde ser lido",
  "digipeater.reason.query": "Não retransmitido: é uma consulta",
  "digipeater.reason.for_us": "Não retransmitido: a mensagem era para esta estação",
  "digipeater.reason.burst": "Não retransmitido: o rádio tinha acabado de enviar vários pacotes seguidos",
  "digipeater.reason.budget":
    "Não retransmitido: o rádio já tinha retransmitido pacotes suficientes nos últimos 5 minutos",
  "digipeater.reason.repeats": "Não retransmitido: o rádio já tinha repetido pacotes suficientes nos últimos 5 minutos",
  "digipeater.reason.share":
    "Não retransmitido: já foram retransmitidas mensagens ou confirmações suficientes desta estação nos últimos 5 minutos",
  "digipeater.reason.floor": "Não retransmitido: outro pacote desta estação foi retransmitido há pouco",
  "digipeater.reason.too_long": "Não retransmitido: o pacote tem {bytes} bytes, o rádio aceita no máximo {most}",
  "digipeater.reason.busy":
    "Não retransmitido: o rádio não conseguiu enviá-lo a tempo, ou outro pacote já esperava por ele",
  "digipeater.reason.displaced": "Não retransmitido: um pacote de um gateway saiu no seu lugar",
  "digipeater.reason.heard_again": "Não retransmitido: outra estação o retransmitiu primeiro",
};
