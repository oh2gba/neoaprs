// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { email as source } from "@/i18n/en/email";
import type { Message } from "@/i18n/message";

export const email: Record<keyof typeof source, Message> = {
  "email.compose": "Escrever um e-mail",
  "email.to": "Para {address}",
  "email.from": "De {address}",
  "email.checked": "E-mail verificado",

  "email.none": "Nenhum e-mail ainda.",
  "email.list": "E-mails",
  "email.delete": "Excluir: {title}",

  "email.check": "Verificar e-mail",
  "email.checking": "Já está verificando",
  "email.about": "Sobre o e-mail",
  "email.about_gateway":
    "O e-mail passa pelo gateway de internet EMAIL-2, então um e-mail pode mostrar {unconfirmed} mesmo tendo chegado.",
  "email.about_check": "{check} pede ao gateway o e-mail que ele guardou para você (24 horas).",

  "email.field.to": "Para",
  "email.field.address": "Endereço de e-mail",
  "email.field.text": "Texto",
  "email.to_tip": "O endereço para onde vai o e-mail. Os usados antes aparecem enquanto você digita.",
  "email.text_tip": "O texto do e-mail. O contador mostra quantos caracteres restam na mensagem.",
  "email.used_before": "Já usados",
  "email.forget": "Esquecer {address}",
  "email.send": "Enviar",

  "email.state.waiting": "Aguardando o rádio",
  "email.state.sending": "Enviando ({attempt} de {max})",
  "email.state.delivered": "Entregue",
  "email.state.rejected": "Rejeitado",
  "email.state.cancelled": "Cancelado",
  "email.state.unconfirmed": "Enviado, nenhuma resposta ouvida",
  "email.state.too_long_for_radio": "Longo demais para o rádio",
  "email.not_confirmed": "Enviado, nenhuma resposta ouvida",
  "email.internet": "Internet",
  "email.internet_down": "A conexão com a Internet não está ativa",
  "email.people": "Quem pode te enviar e-mail",
  "email.people.name": "Nome",
  "email.people.add": "Adicionar",
  "email.people.waiting": "Aguardando o gateway",
  "email.people.copy": "Copiar o texto para a pessoa",
  "email.people.copied": "Copiado",
  "email.people.remove": "Remover {name}",
  "email.people.instructions":
    "Para enviar um e-mail à minha estação de rádio {call}, mande um e-mail assim (uma simples resposta ao meu e-mail não chega):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:seu texto\n\nNo corpo do e-mail, escreva: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
};
