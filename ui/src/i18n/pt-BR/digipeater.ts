// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { digipeater as source } from "@/i18n/en/digipeater";
import type { Message } from "@/i18n/message";

export const digipeater: Record<keyof typeof source, Message> = {
  "digipeater.gateways.title": "Gateways",
  "digipeater.gateways.add_label": "Novo gateway",
  "digipeater.gateways.first": "Primeiro rádio",
  "digipeater.gateways.second": "Segundo rádio",
  "digipeater.gateways.add": "Adicionar",
  "digipeater.gateways.remove": "Remover o gateway entre {first} e {second}",
  "digipeater.sender_path": "Caminho para um remetente",
  "digipeater.wide.caution": "Amplo é para uma estação com alcance muito bom: uma antena alta e uma vista ampla.",
  "digipeater.wide.keep": "Manter Amplo",
  "digipeater.wide.back": "Voltar para Preenchimento",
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
  "digipeater.reason.trapped": "O caminho pedia {hops} saltos: retransmitido uma vez, o resto esgotado",
  "digipeater.reason.internet": "Não retransmitido: veio da Internet",
  "digipeater.reason.duplicate": "Não retransmitido: o mesmo pacote esteve no ar há {sec} s",
  "digipeater.reason.position_soon":
    "Não retransmitido: a última posição saiu há {minutes} min ({every} min entre posições)",
  "digipeater.reason.position_still":
    "Não retransmitido: não se moveu {distance} e a última posição saiu há {minutes} min ({every} min para uma estação parada)",
  "digipeater.reason.kind_soon_weather":
    "Não retransmitido: o último relatório meteorológico saiu há {minutes} min ({every} min entre eles)",
  "digipeater.reason.kind_soon_status":
    "Não retransmitido: o último status saiu há {minutes} min ({every} min entre eles)",
  "digipeater.reason.kind_soon_telemetry":
    "Não retransmitido: a última telemetria saiu há {minutes} min ({every} min entre elas)",
  "digipeater.reason.kind_soon_object": "Não retransmitido: este objeto saiu há {minutes} min ({every} min entre eles)",
  "digipeater.reason.kind_soon_item": "Não retransmitido: este item saiu há {minutes} min ({every} min entre eles)",
  "digipeater.reason.kind_soon_other":
    "Não retransmitido: o último pacote deste tipo saiu há {minutes} min ({every} min entre eles)",
  "digipeater.reason.not_sent": "Não retransmitido",
  "digipeater.reason.station_full": "Não retransmitido: {call} já teve a sua parte por agora",
  "digipeater.reason.unreadable": "Não retransmitido: não pôde ser lido",
  "digipeater.reason.query": "Não retransmitido: uma consulta é respondida pela estação que a ouve",
  "digipeater.reason.for_us": "Não retransmitido: uma mensagem para esta estação",
  "digipeater.reason.burst": "Não retransmitido: o rádio já tinha enviado o máximo de uma rajada",
  "digipeater.reason.budget": "Não retransmitido: o rádio já tinha retransmitido o máximo em 5 minutos",
  "digipeater.reason.repeats": "Não retransmitido: o rádio já tinha repetido o máximo em 5 minutos",
  "digipeater.reason.share": "Não retransmitido: a parte de mensagens ou confirmações da estação em 5 minutos já saiu",
  "digipeater.reason.floor":
    "Não retransmitido: um pacote da estação que não é mensagem saiu dentro do mínimo do rádio",
  "digipeater.reason.too_long": "Não retransmitido: {bytes} bytes, o rádio comporta {most}",
  "digipeater.reason.busy":
    "Não retransmitido: o rádio ficou transmitindo ou ocupado tempo demais, ou outro quadro esperava",
  "digipeater.reason.displaced": "Não retransmitido: um quadro de um gateway tomou o seu lugar",
  "digipeater.reason.heard_again": "Não retransmitido: a cópia de outra estação foi ouvida primeiro",
};
