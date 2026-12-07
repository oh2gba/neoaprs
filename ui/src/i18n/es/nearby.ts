// The Nearby tab: the digipeaters, voice frequencies, iGates and stations heard direct around us.
export const nearby = {
  "nearby.digipeaters": "Digipeaters",
  "nearby.voice": "Frecuencias de voz",
  "nearby.igates": "iGates",
  "nearby.direct": "Escuchadas en directo",
  "nearby.none_yet": "ninguna todavía",
  "nearby.details": "Detalles",
  "nearby.repeated": { one: "{n} paquete repetido", other: "{n} paquetes repetidos" },
  "nearby.symbol_only": "símbolo de digipeater",
  "nearby.not_heard": "no se ha escuchado ningún paquete suyo",
  "nearby.range_phg": "alcance PHG {distance}",
  "nearby.range": "alcance {distance}",
  "nearby.reported_by": "informado por {call}",
  "nearby.gated": { one: "{n} paquete pasado desde internet", other: "{n} paquetes pasados desde internet" },
  "nearby.igate_says": "dice que es un iGate",
  "nearby.igate_symbol": "símbolo de iGate",
  "nearby.direct_last": "última vez en directo {when}",
  "nearby.explain.ask.title": "Pregunta quién está ahí",
  "nearby.explain.ask.line1": "Sale por radio una pregunta corta a las estaciones que te oyen.",
  "nearby.explain.ask.line2":
    "Elige a quién preguntar: a todos, a los iGates o a las estaciones meteorológicas. Las que responden aparecen en el mapa y en {stations}.",
  "nearby.explain.ask.picture": "Tu estación {call} envía ?APRS? por radio, y las estaciones de alrededor responden.",
  "nearby.explain.digipeaters.title": "Los digipeaters te llevan más lejos",
  "nearby.explain.digipeaters.word": "digipeater",
  "nearby.explain.digipeaters.line1":
    "Un digipeater repite tus paquetes, así llegan a estaciones que tu propia antena no alcanza.",
  "nearby.explain.digipeaters.line2":
    "La lista muestra los digipeaters que ha oído tu radio, los más cercanos primero.",
  "nearby.explain.digipeaters.picture": "Tu estación {call} transmite, un digipeater repite el paquete y Q1ABC lo oye.",
  "nearby.explain.voice.title": "Dónde llamar en fonía",
  "nearby.explain.voice.line1":
    "Estaciones y objetos, como los repetidores, pueden dar una frecuencia de voz en la que llamarlos.",
  "nearby.explain.voice.line2": "La lista muestra esas frecuencias, las más cercanas primero.",
  "nearby.explain.voice.picture": "Q1ABC envía 145.600MHz, y la lista muestra Q1ABC con 145.600 MHz.",
  "nearby.explain.igates.title": "Los iGates unen radio e Internet",
  "nearby.explain.igates.line1":
    "Un iGate pasa a Internet lo que oye por radio. Algunos también pasan mensajes de vuelta a la radio.",
  "nearby.explain.igates.line2": "Con un iGate a tu alcance, estaciones lejanas te ven en Internet.",
  "nearby.explain.igates.picture":
    "Tu estación {call} transmite por radio, y el iGate Q7IGT-1 pasa el paquete a Internet.",
  "nearby.explain.direct.title": "Oídas por tu propia antena",
  "nearby.explain.direct.line1": "Estas estaciones llegaron a tu radio en directo, sin un digipeater en medio.",
  "nearby.explain.direct.line2":
    "Las más cercanas van primero; la más lejana muestra hasta dónde oye tu propia antena.",
  "nearby.explain.direct.picture": "Tu estación {call} oye a Q1ABC en directo, sin un digipeater en medio.",
  "nearby.ask": "Preguntar alrededor",
  "nearby.ask_kind_label": "Qué preguntar",
  "nearby.ask_kind.aprs": "Quién está",
  "nearby.ask_kind.igate": "iGates",
  "nearby.ask_kind.wx": "Estaciones meteorológicas",
  "nearby.ask_button": "Preguntar",
  "nearby.ask_title": "Enviar {query} una vez, por radio",
  "nearby.ask_wait": "Preguntado hace un momento: de nuevo en {seconds} s",
  "nearby.ask_refused": "No enviado: {reason}",
  "nearby.ask_sent.aprs": "Preguntado quién está a las {time} por {path}; las respuestas llegan al mapa y a Estaciones",
  "nearby.ask_sent.igate":
    "Preguntado a los iGates a las {time} por {path}; las respuestas llegan al mapa y a Estaciones",
  "nearby.ask_sent.wx":
    "Preguntado a las estaciones meteorológicas a las {time} por {path}; las respuestas llegan al mapa y a Estaciones",
  "nearby.ask_sent_own.aprs": "Preguntado quién está a las {time}; las respuestas llegan al mapa y a Estaciones",
  "nearby.ask_sent_own.igate": "Preguntado a los iGates a las {time}; las respuestas llegan al mapa y a Estaciones",
  "nearby.ask_sent_own.wx":
    "Preguntado a las estaciones meteorológicas a las {time}; las respuestas llegan al mapa y a Estaciones",
  "nearby.ask_new_counting": {
    "=0": "Escuchando estaciones calladas en los {min} minutos anteriores…",
    one: "{n} estación callada en los {min} minutos anteriores ha hablado desde entonces…",
    other: "{n} estaciones calladas en los {min} minutos anteriores han hablado desde entonces…",
  },
  "nearby.ask_new": {
    "=0": "Ninguna estación callada en los {min} minutos anteriores habló en los {after} minutos siguientes",
    one: "{n} estación callada en los {min} minutos anteriores habló en los {after} minutos siguientes",
    other: "{n} estaciones calladas en los {min} minutos anteriores hablaron en los {after} minutos siguientes",
  },
  "nearby.ask_new_title":
    "{calls}. Seguramente casi todas son respuestas; una estación cuya baliza cayó en esos minutos cuenta también.",
  "nearby.ask_new_note":
    "Estaciones oídas por radio tras la consulta que no se oyeron en los {min} minutos anteriores. Casi todas serán respuestas; una baliza que cayó entonces cuenta también.",
};
