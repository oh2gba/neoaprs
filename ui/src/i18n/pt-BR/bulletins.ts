// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { bulletins as source } from "@/i18n/en/bulletins";
import type { Message } from "@/i18n/message";

export const bulletins: Record<keyof typeof source, Message> = {
  "bulletins.section.announcement": "Avisos",
  "bulletins.section.bulletin": "Boletins",
  "bulletins.section.group": "Mensagens de grupo",
  "bulletins.section.nws": "Serviço meteorológico",

  "bulletins.empty": "Nada no mural.",
  "bulletins.delete_title": "Excluir (parar de enviar)",
  "bulletins.delete_own": "Excluir o nosso boletim {slot}",
  "bulletins.delete": "Excluir o boletim {slot} de {sender}",
  "bulletins.to": "para",
  "bulletins.ours": "nosso",
  "bulletins.posted": "publicado {time}",
  "bulletins.heard_title": "recebido pela primeira vez {first}, pela última vez {last}",
  "bulletins.heard": { "=1": "recebido uma vez, há {span}", other: "recebido {n} vezes, há {span}" },

  "bulletins.post_label": "Publicar um boletim",
  "bulletins.kind": "Tipo",
  "bulletins.kind_name.bulletin": "Boletim",
  "bulletins.kind_name.announcement": "Aviso",
  "bulletins.kind_name.group": "Boletim de grupo",
  "bulletins.sent_for": "Enviado por",
  "bulletins.group": "Grupo",
  "bulletins.group_placeholder": "Nome",
  "bulletins.text": "Texto",
  "bulletins.tip.hours": { one: "{n} hora", other: "{n} horas" },
  "bulletins.tip.days": { one: "{n} dia", other: "{n} dias" },
  "bulletins.explain.board.title": "Uma mensagem para todos",
  "bulletins.explain.board.example": "Rodada às 19:00",
  "bulletins.explain.board.line1": "Cada estação que recebe um boletim o mostra no seu mural.",
  "bulletins.explain.board.line2": "Use para horários de rodadas, eventos e avisos.",
  "bulletins.explain.board.picture":
    "Sua estação {call} envia o boletim BLN1, e ele aparece no mural de cada estação que o recebe.",
  "bulletins.explain.kind.title": "Boletim, aviso, grupo",
  "bulletins.explain.kind.line1": "Um boletim é para agora, um aviso fica por dias.",
  "bulletins.explain.kind.line2": "Um boletim de grupo leva o nome de um grupo.",
  "bulletins.explain.kind.picture":
    "Sua estação {call} envia BLN1 para um boletim, BLNA para um aviso e BLN3HAMS para um boletim do grupo HAMS.",
  "bulletins.explain.sent_for.title": "Por quanto tempo é enviado",
  "bulletins.explain.sent_for.line1":
    "Sua estação envia o boletim de novo e de novo, para que quem escutar mais tarde também o receba.",
  "bulletins.explain.sent_for.line2": "Quando o tempo escolhido aqui acaba, ele para.",
  "bulletins.explain.sent_for.picture":
    "Sua estação {call} envia BLN1 de novo e de novo, com frequência no início e depois menos, até passarem as 4 horas.",
  "bulletins.explain.group.title": "Um boletim para um grupo",
  "bulletins.explain.group.line1": "O nome do grupo vai junto com o boletim, como em BLN3HAMS.",
  "bulletins.explain.group.line2": "As estações o exibem, a menos que o operador tenha escolhido outros grupos.",
  "bulletins.explain.group.picture":
    "Sua estação {call} envia BLN3HAMS, e ele aparece no mural das estações que seguem o grupo HAMS.",
  "bulletins.post": "Publicar",
};
