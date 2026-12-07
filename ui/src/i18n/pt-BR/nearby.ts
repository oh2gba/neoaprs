// The Nearby tab: the digipeaters, voice frequencies, iGates and stations heard direct around us.
export const nearby = {
  "nearby.digipeaters": "Digipeaters",
  "nearby.voice": "Frequências de voz",
  "nearby.igates": "iGates",
  "nearby.direct": "Recebidas direto",
  "nearby.none_yet": "nenhuma ainda",
  "nearby.details": "Detalhes",
  "nearby.repeated": { one: "{n} pacote repetido", other: "{n} pacotes repetidos" },
  "nearby.symbol_only": "símbolo de digipeater",
  "nearby.not_heard": "nenhum pacote seu recebido",
  "nearby.range_phg": "alcance PHG {distance}",
  "nearby.range": "alcance {distance}",
  "nearby.reported_by": "informado por {call}",
  "nearby.gated": { one: "{n} pacote passado da internet", other: "{n} pacotes passados da internet" },
  "nearby.igate_says": "diz ser um iGate",
  "nearby.igate_symbol": "símbolo de iGate",
  "nearby.direct_last": "último recebimento direto {when}",
  "nearby.explain.ask.title": "Pergunte quem está por aí",
  "nearby.explain.ask.line1": "Uma pergunta curta sai pelo rádio para as estações que te ouvem.",
  "nearby.explain.ask.line2":
    "Escolha a quem perguntar: a todos, aos iGates ou às estações meteorológicas. As que respondem aparecem no mapa e em {stations}.",
  "nearby.explain.ask.picture": "Sua estação {call} envia ?APRS? pelo rádio, e as estações em volta respondem.",
  "nearby.explain.digipeaters.title": "Digipeaters levam você mais longe",
  "nearby.explain.digipeaters.word": "digipeater",
  "nearby.explain.digipeaters.line1":
    "Um digipeater repete seus pacotes, e assim eles chegam a estações que sua própria antena não alcança.",
  "nearby.explain.digipeaters.line2": "A lista mostra os digipeaters que seu rádio ouviu, os mais próximos primeiro.",
  "nearby.explain.digipeaters.picture": "Sua estação {call} transmite, um digipeater repete o pacote e Q1ABC o ouve.",
  "nearby.explain.voice.title": "Onde chamar em fonia",
  "nearby.explain.voice.line1":
    "Estações e objetos, como repetidoras, podem informar uma frequência de voz para chamá-los.",
  "nearby.explain.voice.line2": "A lista mostra essas frequências, as mais próximas primeiro.",
  "nearby.explain.voice.picture": "Q1ABC envia 145.600MHz, e a lista mostra Q1ABC com 145.600 MHz.",
  "nearby.explain.igates.title": "iGates ligam rádio e Internet",
  "nearby.explain.igates.line1":
    "Um iGate passa para a Internet o que ouve pelo rádio. Alguns também passam mensagens de volta para o rádio.",
  "nearby.explain.igates.line2": "Com um iGate ao alcance, estações distantes veem você na Internet.",
  "nearby.explain.igates.picture":
    "Sua estação {call} transmite pelo rádio, e o iGate Q7IGT-1 passa o pacote para a Internet.",
  "nearby.explain.direct.title": "Ouvidas pela sua própria antena",
  "nearby.explain.direct.line1": "Estas estações chegaram ao seu rádio direto, sem um digipeater no meio.",
  "nearby.explain.direct.line2":
    "As mais próximas vêm primeiro; a mais distante mostra até onde sua própria antena ouve.",
  "nearby.explain.direct.picture": "Sua estação {call} ouve Q1ABC direto, sem um digipeater no meio.",
  "nearby.ask": "Perguntar ao redor",
  "nearby.ask_kind_label": "O que perguntar",
  "nearby.ask_kind.aprs": "Quem está por perto",
  "nearby.ask_kind.igate": "iGates",
  "nearby.ask_kind.wx": "Estações meteorológicas",
  "nearby.ask_button": "Perguntar",
  "nearby.ask_title": "Enviar {query} uma vez, pelo rádio",
  "nearby.ask_wait": "Perguntado agora há pouco: de novo em {seconds} s",
  "nearby.ask_refused": "Não enviado: {reason}",
  "nearby.ask_sent.aprs":
    "Perguntado quem está por perto às {time} via {path}; as respostas chegam ao mapa e a Estações",
  "nearby.ask_sent.igate": "Perguntado aos iGates às {time} via {path}; as respostas chegam ao mapa e a Estações",
  "nearby.ask_sent.wx":
    "Perguntado às estações meteorológicas às {time} via {path}; as respostas chegam ao mapa e a Estações",
  "nearby.ask_sent_own.aprs": "Perguntado quem está por perto às {time}; as respostas chegam ao mapa e a Estações",
  "nearby.ask_sent_own.igate": "Perguntado aos iGates às {time}; as respostas chegam ao mapa e a Estações",
  "nearby.ask_sent_own.wx": "Perguntado às estações meteorológicas às {time}; as respostas chegam ao mapa e a Estações",
  "nearby.ask_new_counting": {
    "=0": "Aguardando estações caladas nos {min} minutos anteriores…",
    one: "{n} estação calada nos {min} minutos anteriores falou desde então…",
    other: "{n} estações caladas nos {min} minutos anteriores falaram desde então…",
  },
  "nearby.ask_new": {
    "=0": "Nenhuma estação calada nos {min} minutos anteriores falou nos {after} minutos seguintes",
    one: "{n} estação calada nos {min} minutos anteriores falou nos {after} minutos seguintes",
    other: "{n} estações caladas nos {min} minutos anteriores falaram nos {after} minutos seguintes",
  },
  "nearby.ask_new_title":
    "{calls}. Provavelmente quase todas são respostas; uma estação cujo beacon caiu nesses minutos também conta.",
  "nearby.ask_new_note":
    "Estações ouvidas pelo rádio após a consulta que não tinham sido ouvidas nos {min} minutos anteriores. Quase todas serão respostas; um beacon nessa hora também conta.",
};
