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
  "email.explain.write.title": "Seu e-mail passa por um gateway",
  "email.explain.write.line1": "Sua estação envia o e-mail ao gateway EMAIL-2, que o repassa como um e-mail comum.",
  "email.explain.write.line2":
    'O gateway nem sempre responde, então um e-mail pode mostrar "{unconfirmed}" mesmo tendo chegado.',
  "email.explain.write.picture":
    "Sua estação {call} envia anna@example.org Hello ao gateway EMAIL-2, que manda Hello por e-mail para anna@example.org.",
  "email.explain.mail.title": "E-mail esperando por você",
  "email.explain.mail.line1":
    'Quando um e-mail para você não chega à sua estação, o gateway o guarda. Toque em "{check}" para recebê-lo.',
  "email.explain.mail.line2": "O gateway o guarda por 24 horas, então verifique pelo menos uma vez por dia.",
  "email.explain.mail.picture":
    "Sua estação {call} envia get ao EMAIL-2, e o gateway devolve o e-mail que guardou para você, por até 24 horas.",
  "email.explain.people.title": "Quem pode te escrever",
  "email.explain.people.line1":
    "Só as pessoas desta lista podem mandar e-mail para sua estação. O gateway não deixa passar e-mail de mais ninguém.",
  "email.explain.people.line2":
    'Adicione uma pessoa e toque em "{copy}": o texto diz a ela exatamente como te escrever.',
  "email.explain.people.picture":
    "Um e-mail de anna@example.org com userid:anna: dentro passa pelo EMAIL-2 até sua estação {call}.",
  "email.people.remove": "Remover {name}",
  "email.people.instructions":
    "Para enviar um e-mail à minha estação de rádio {call}, mande um e-mail assim (uma simples resposta ao meu e-mail não chega):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:seu texto\n\nNo corpo do e-mail, escreva: userid:{name}:",

  "email.date_time": "{day} {month} {time}",
};
