import type { email as en } from "@/i18n/en/email";
import type { Message } from "@/i18n/message";

export const email: Readonly<Record<keyof typeof en, Message>> = {
  "email.compose": "Escribir un correo",
  "email.to": "Para {address}",
  "email.from": "De {address}",
  "email.checked": "Correo consultado",

  "email.none": "Aún no hay correo.",
  "email.list": "Correo",
  "email.delete": "Eliminar: {title}",

  "email.check": "Consultar correo",
  "email.checking": "Ya consultando",
  "email.about": "Acerca del correo",
  "email.about_gateway":
    "El correo pasa por la pasarela de internet EMAIL-2, así que un correo puede mostrar {unconfirmed} aunque haya llegado.",
  "email.about_check": "{check} pide a la pasarela el correo que guardó para ti (24 horas).",

  "email.field.to": "Para",
  "email.field.address": "Dirección de correo",
  "email.field.text": "Texto",
  "email.to_tip": "La dirección a la que va el correo. Las usadas antes aparecen al escribir.",
  "email.text_tip": "El texto del correo. El contador muestra cuántos caracteres quedan en el mensaje.",
  "email.used_before": "Usadas antes",
  "email.forget": "Olvidar {address}",
  "email.send": "Enviar",

  "email.state.waiting": "Esperando a la radio",
  "email.state.sending": "Enviando ({attempt} de {max})",
  "email.state.delivered": "Entregado",
  "email.state.rejected": "Rechazado",
  "email.state.cancelled": "Cancelado",
  "email.state.unconfirmed": "Enviado, sin respuesta oída",
  "email.state.too_long_for_radio": "Demasiado largo para la radio",
  "email.not_confirmed": "Enviado, sin respuesta oída",
  "email.internet": "Internet",
  "email.internet_down": "La conexión a Internet no está activa",
  "email.people": "Quién puede escribirte",
  "email.people.name": "Nombre",
  "email.people.add": "Añadir",
  "email.people.waiting": "Esperando a la pasarela",
  "email.people.copy": "Copiar el texto para esa persona",
  "email.people.copied": "Copiado",
  "email.people.remove": "Quitar a {name}",
  "email.people.instructions":
    "Para escribir un correo a mi estación de radio {call}, envía un correo así (una simple respuesta a mi correo no llega):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:tu texto\n\nEn el cuerpo del correo escribe: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
};
