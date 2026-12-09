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
  "bulletins.explain.board.title": "Un mensaje para todos",
  "bulletins.explain.board.example": "Rueda 19:00",
  "bulletins.explain.board.line1": "Cada estación que oye un boletín lo muestra en su tablón.",
  "bulletins.explain.board.line2": "Úsalo para horarios de ruedas, eventos y avisos.",
  "bulletins.explain.board.picture":
    "Tu estación {call} envía el boletín BLN1, y aparece en el tablón de cada estación que lo oye.",
  "bulletins.explain.kind.title": "Boletín, anuncio, grupo",
  "bulletins.explain.kind.line1": "Un boletín es para ahora, un anuncio se queda días.",
  "bulletins.explain.kind.line2": "Un boletín de grupo lleva el nombre de un grupo.",
  "bulletins.explain.kind.picture":
    "Tu estación {call} envía BLN1 para un boletín, BLNA para un anuncio y BLN3HAMS para un boletín del grupo HAMS.",
  "bulletins.explain.sent_for.title": "Cuánto tiempo se envía",
  "bulletins.explain.sent_for.line1":
    "Tu estación envía el boletín una y otra vez, para que también lo reciba quien escuche más tarde.",
  "bulletins.explain.sent_for.line2": "Cuando pasa el tiempo elegido aquí, se detiene.",
  "bulletins.explain.sent_for.picture":
    "Tu estación {call} envía BLN1 una y otra vez, a menudo al principio y luego menos, hasta que pasan las 4 horas.",
  "bulletins.explain.group.title": "Un boletín para un grupo",
  "bulletins.explain.group.line1": "El nombre del grupo va con el boletín, como en BLN3HAMS.",
  "bulletins.explain.group.line2": "Las estaciones lo muestran salvo que su operador eligiera otros grupos.",
  "bulletins.explain.group.picture":
    "Tu estación {call} envía BLN3HAMS, y aparece en el tablón de las estaciones que siguen al grupo HAMS.",
  "bulletins.post": "Publicar",
};
