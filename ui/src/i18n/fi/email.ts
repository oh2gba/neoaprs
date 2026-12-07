// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { email as source } from "@/i18n/en/email";
import type { Message } from "@/i18n/message";

export const email: Record<keyof typeof source, Message> = {
  "email.compose": "Kirjoita sähköposti",
  "email.to": "Vastaanottaja {address}",
  "email.from": "Lähettäjä {address}",
  "email.checked": "Sähköposti tarkistettu",

  "email.none": "Ei vielä sähköpostia.",
  "email.list": "Sähköposti",
  "email.delete": "Poista: {title}",

  "email.check": "Tarkista sähköposti",
  "email.checking": "Tarkistus on jo käynnissä",

  "email.field.to": "Vastaanottaja",
  "email.field.address": "Sähköpostiosoite",
  "email.field.text": "Teksti",
  "email.to_tip": "Osoite, johon viesti lähetetään. Aiemmin käytetyt osoitteet näkyvät kirjoittaessasi.",
  "email.text_tip": "Viestin sisältö. Laskuri näyttää, montako merkkiä viestissä on vielä jäljellä.",
  "email.used_before": "Aiemmin käytetyt",
  "email.forget": "Unohda {address}",
  "email.send": "Lähetä",

  "email.state.waiting": "Odottaa radiota",
  "email.state.sending": "Lähetetään ({attempt}/{max})",
  "email.state.delivered": "Toimitettu",
  "email.state.rejected": "Hylätty",
  "email.state.cancelled": "Peruttu",
  "email.state.unconfirmed": "Lähetetty, vastausta ei kuultu",
  "email.state.too_long_for_radio": "Liian pitkä radiolle",
  "email.not_confirmed": "Lähetetty, vastausta ei kuultu",
  "email.internet": "Internet",
  "email.internet_down": "Internet-yhteys ei ole käytössä",
  "email.people": "Ketkä saavat lähettää sinulle sähköpostia",
  "email.people.name": "Nimi",
  "email.people.add": "Lisää",
  "email.people.waiting": "Odottaa yhdyskäytävää",
  "email.people.copy": "Kopioi teksti hänelle",
  "email.people.copied": "Kopioitu",
  "email.explain.write.title": "Sähköpostisi kulkee yhdyskäytävän kautta",
  "email.explain.write.line1":
    "Asemasi lähettää viestin yhdyskäytävälle EMAIL-2, joka välittää sen tavallisena sähköpostina.",
  "email.explain.write.line2":
    "Yhdyskäytävä ei aina vastaa, joten viestin tilana voi näkyä ”{unconfirmed}”, vaikka se on perillä.",
  "email.explain.write.picture":
    "Asemasi {call} lähettää anna@example.org Hello yhdyskäytävälle EMAIL-2, joka lähettää Hello sähköpostina osoitteeseen anna@example.org.",
  "email.explain.mail.title": "Sinua odottava sähköposti",
  "email.explain.mail.line1":
    "Kun sinulle tullut posti ei tavoita asemaasi, yhdyskäytävä säilyttää sen. Hae se painamalla ”{check}”.",
  "email.explain.mail.line2": "Yhdyskäytävä säilyttää sitä 24 tuntia, joten tarkista vähintään kerran päivässä.",
  "email.explain.mail.picture":
    "Asemasi {call} lähettää get EMAIL-2:lle, ja yhdyskäytävä palauttaa sinulle säilyttämänsä postin, enintään 24 tunnin ajalta.",
  "email.explain.people.title": "Ketkä saavat kirjoittaa sinulle",
  "email.explain.people.line1":
    "Vain tämän listan henkilöt voivat lähettää asemallesi sähköpostia. Yhdyskäytävä ei päästä muiden postia läpi.",
  "email.explain.people.line2":
    "Lisää henkilö ja paina sitten ”{copy}”: teksti kertoo hänelle tarkalleen, miten hän kirjoittaa sinulle.",
  "email.explain.people.picture":
    "Posti osoitteesta anna@example.org, jossa on userid:anna:, kulkee EMAIL-2:n kautta asemallesi {call}.",
  "email.people.remove": "Poista {name}",
  "email.people.instructions":
    "Jos haluat lähettää sähköpostia radioasemalleni {call}, lähetä viesti näin (pelkkä vastaus postiini ei mene perille):\n\nFrom: {address}\nTo: {mailbox}\nSubject: {call}:tekstisi\n\nKirjoita viestin tekstiosaan: userid:{name}:",

  "email.date_time": "{day}. {month} {time}",
} as const;
