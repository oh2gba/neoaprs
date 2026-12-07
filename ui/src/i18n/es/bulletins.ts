import type { bulletins as en } from "@/i18n/en/bulletins";
import type { Message } from "@/i18n/message";

export const bulletins: Readonly<Record<keyof typeof en, Message>> = {
  "bulletins.section.announcement": "Anuncios",
  "bulletins.section.bulletin": "Boletines",
  "bulletins.section.group": "Mensajes de grupo",
  "bulletins.section.nws": "Servicio meteorológico",

  "bulletins.empty": "No hay nada en el tablón.",
  "bulletins.delete_title": "Eliminar (dejar de enviar)",
  "bulletins.delete_own": "Eliminar nuestro boletín {slot}",
  "bulletins.delete": "Eliminar el boletín {slot} de {sender}",
  "bulletins.to": "para",
  "bulletins.ours": "nuestro",
  "bulletins.posted": "publicado {time}",
  "bulletins.heard_title": "escuchado por primera vez {first}, por última vez {last}",
  "bulletins.heard": { "=1": "escuchado una vez, hace {span}", other: "escuchado {n} veces, hace {span}" },

  "bulletins.post_label": "Publicar un boletín",
  "bulletins.kind": "Tipo",
  "bulletins.kind_name.bulletin": "Boletín",
  "bulletins.kind_name.announcement": "Anuncio",
  "bulletins.kind_name.group": "Boletín de grupo",
  "bulletins.sent_for": "Enviado durante",
  "bulletins.group": "Grupo",
  "bulletins.group_placeholder": "Nombre",
  "bulletins.text": "Texto",
  "bulletins.tip.hours": { one: "{n} hora", other: "{n} horas" },
  "bulletins.tip.days": { one: "{n} día", other: "{n} días" },
  "bulletins.tip.sent_for": "Cuánto tiempo se repite la publicación, contado desde su primer paquete.",
  "bulletins.tip.group1":
    "El nombre forma parte de la dirección, como en BLN3HAMS, así que cada estación escucha el boletín y lo muestra, salvo que su operador haya elegido otros grupos.",
  "bulletins.tip.group2": "NeoAPRS muestra los boletines de todos los grupos que escucha, en Mensajes de grupo.",
  "bulletins.tip.text1": "Hasta {max} caracteres imprimibles, sin ninguno de {forbidden}.",
  "bulletins.tip.text_repeat":
    "Sale en un solo paquete de radio, repetido durante el tiempo elegido en Enviado durante.",
  "bulletins.explain.board.title": "Un mensaje para todos",
  "bulletins.explain.board.example": "Rueda 19:00",
  "bulletins.explain.board.line1":
    "Un boletín es un mensaje para todos. Aparece en el tablón de cada estación que lo oye.",
  "bulletins.explain.board.line2": "Úsalo para horarios de ruedas, eventos y avisos.",
  "bulletins.explain.board.picture":
    "Tu estación {call} envía el boletín BLN1, y aparece en el tablón de cada estación que lo oye.",
  "bulletins.explain.kind.title": "Boletín, anuncio, grupo",
  "bulletins.explain.kind.line1":
    "Un boletín es para lo que importa ahora, un anuncio para lo que sigue siendo cierto durante días. Ambos llegan a todos.",
  "bulletins.explain.kind.line2":
    "Un boletín de grupo lleva el nombre de un grupo. Las estaciones lo muestran salvo que su operador eligiera otros grupos.",
  "bulletins.explain.kind.picture":
    "Tu estación {call} envía BLN1 para un boletín, BLNA para un anuncio y BLN3HAMS para un boletín del grupo HAMS.",
  "bulletins.post": "Publicar",
};
