// The Nearby tab: the digipeaters, voice frequencies, iGates and stations heard direct around us.
export const nearby = {
  "nearby.digipeaters": "Digipeaters",
  "nearby.digipeaters_help":
    "Estaciones que repitieron paquetes que escuchamos, y estaciones con símbolo de digipeater.",
  "nearby.digipeaters_tip_label": "Sobre el alcance",
  "nearby.digipeaters_tip":
    "Un digipeater repite lo que oye. Las estaciones dentro de su círculo lo alcanzan; las de fuera no.",
  "nearby.voice": "Frecuencias de voz",
  "nearby.voice_help": "Estaciones, objetos e ítems que dieron una frecuencia para llamar.",
  "nearby.igates": "iGates",
  "nearby.igates_help":
    "Estaciones que pusieron en el aire paquetes de internet, dijeron ser un iGate o tienen el símbolo de iGate.",
  "nearby.igates_tip_label": "Sobre los iGates",
  "nearby.igates_tip": "Un iGate pasa paquetes entre la radio e internet, para que te vean estaciones lejanas.",
  "nearby.direct": "Escuchadas en directo",
  "nearby.direct_help":
    "Estaciones escuchadas sin ningún digipeater de por medio: las que están al alcance en símplex.",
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
  "nearby.ask": "Preguntar alrededor",
  "nearby.ask_tip_label": "Sobre preguntar alrededor",
  "nearby.ask_tip":
    "Envía una consulta por radio. Las estaciones responden con su posición, los iGates con lo que hacen, las meteorológicas con su tiempo.",
  "nearby.ask_kind_label": "Qué preguntar",
  "nearby.ask_radio_label": "Radio",
  "nearby.ask_kind.aprs": "Quién está",
  "nearby.ask_kind.igate": "iGates",
  "nearby.ask_kind.wx": "Estaciones meteorológicas",
  "nearby.ask_button": "Preguntar",
  "nearby.ask_title": "Enviar {query} una vez, por radio",
  "nearby.ask_wait": "Preguntado hace un momento: de nuevo en {seconds} s",
  "nearby.ask_help": "Pide a las estaciones al alcance de radio que se den a conocer.",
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
