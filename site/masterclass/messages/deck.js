document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});

// all words the viewer reads live here, one block per language; calls, paths and packets are data and stay in the slides
const STR={en:{
 "title": "NeoAPRS Masterclass",
 "brand": "Masterclass",
 "prev": "Previous slide",
 "next": "Next slide",
 "t.h": "Masterclass APRS",
 "t.sub": "Messages",
 "en.h": "Messages",
 "en.2": "End of this part",
 "kd.msg": "Message",
 "kd.ack": "Ack",
 "mc.flag": "Part of a series",
 "mc.h": "NeoAPRS Masterclass",
 "mc.lead": "How a message reaches one station, and how you know it arrived.",
 "mc.lang": "Language",
 "mc.p1": "Part 1: The basics",
 "mc.p2": "Part 2: The PATH",
 "mc.p3": "Messages",
 "mc.p4": "E-mail",
 "am.1": "From one station to one station",
 "am.2": "Others hear it too, but it is not for them",
 "am.h": "A message",
 "ak.h": "The ack",
 "n.msg": "a message to {0}",
 "n.ack": "{0} answers with an ack",
 "n.done": "{0}: message 7 has arrived",
 "ta.1": "NeoAPRS tries up to 4 times",
 "ta.h": "No ack: try again",
 "la.1": "The message arrived, the ack did not",
 "la.2": "The message may still have arrived",
 "la.h": "A lost ack",
 "sh.1": "characters in one message",
 "sh.h": "Short",
 "in.1": "The Messages tab",
 "in.2": "One line for each station",
 "in.3": "Write here, press Send",
 "in.h": "In NeoAPRS",
 "dl.1": "The tick: the ack came back",
 "dl.2": "Under it: the way the message went",
 "dl.h": "Acked",
 "tw.1": "The first try got no ack",
 "tw.2": "The second try did",
 "tw.h": "Sent twice",
 "fl.1": "4 tries, and no ack came",
 "fl.2": "Retry sends it again",
 "fl.h": "No answer",
 "rm.1": "The station you write to",
 "rx.you": "You",
 "rm.2": "Q1ABC-9, in Helsinki",
 "rm.3": "Two digipeaters in between",
 "rm.h": "A real example",
 "wr.1": "Open the conversation with OH2GBA",
 "wr.2": "Write the text",
 "wr.3": "Press Send",
 "wr.h": "Example: write",
 "ar.1": "YOU SEND",
 "ar.2": "THE DIGIPEATERS REPEAT IT",
 "ar.3": "OH2GBA has your message",
 "ar.h": "Example: on the air",
 "bk.1": "OH2GBA ANSWERS",
 "bk.2": "THE DIGIPEATERS REPEAT IT BACK",
 "bk.3": "The tick appears: acked",
 "bk.h": "Example: the ack",
}};
STR["de"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "prev": "Vorherige Folie", "next": "Nächste Folie", "t.h": "Masterclass APRS", "t.sub": "Nachrichten", "en.h": "Nachrichten", "en.2": "Ende dieses Teils", "kd.msg": "Nachricht", "kd.ack": "Ack", "mc.flag": "Teil einer Reihe", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Wie eine Nachricht genau eine Station erreicht und wie du weißt, dass sie ankam.", "mc.lang": "Sprache", "mc.p1": "Teil 1: Die Grundlagen", "mc.p2": "Teil 2: Der PATH", "mc.p3": "Nachrichten", "mc.p4": "E-Mail", "am.1": "Von einer Station an eine Station", "am.2": "Andere hören mit, aber sie ist nicht für sie", "am.h": "Eine Nachricht", "ak.h": "Das Ack", "n.msg": "eine Nachricht an {0}", "n.ack": "{0} antwortet mit einem Ack", "n.done": "{0}: Nachricht 7 ist angekommen", "ta.1": "NeoAPRS versucht es bis zu 4-mal", "ta.h": "Kein Ack: noch einmal", "la.1": "Die Nachricht kam an, das Ack nicht", "la.2": "Die Nachricht kann trotzdem angekommen sein", "la.h": "Ein verlorenes Ack", "sh.1": "Zeichen in einer Nachricht", "sh.h": "Kurz", "in.1": "Der Tab Nachrichten", "in.2": "Eine Zeile pro Station", "in.3": "Hier schreiben, Senden drücken", "in.h": "In NeoAPRS", "dl.1": "Der Haken: das Ack kam zurück", "dl.2": "Darunter: der Weg der Nachricht", "dl.h": "Quittiert", "tw.1": "Der erste Versuch bekam kein Ack", "tw.2": "Der zweite schon", "tw.h": "Zweimal gesendet", "fl.1": "4 Versuche, und kein Ack kam", "fl.2": "Erneut senden: noch einmal", "fl.h": "Keine Antwort", "rm.1": "Die Station, der du schreibst", "rx.you": "Du", "rm.2": "Q1ABC-9, in Helsinki", "rm.3": "Zwei Digipeater dazwischen", "rm.h": "Ein echtes Beispiel", "wr.1": "Öffne die Unterhaltung mit OH2GBA", "wr.2": "Schreib den Text", "wr.3": "Drück Senden", "wr.h": "Beispiel: schreiben", "ar.1": "DU SENDEST", "ar.2": "DIE DIGIPEATER WIEDERHOLEN ES", "ar.3": "OH2GBA hat deine Nachricht", "ar.h": "Beispiel: über Funk", "bk.1": "OH2GBA ANTWORTET", "bk.2": "DIE DIGIPEATER WIEDERHOLEN ES ZURÜCK", "bk.3": "Der Haken erscheint: quittiert", "bk.h": "Beispiel: das Ack"};
STR["es"]={"title": "Masterclass de NeoAPRS", "brand": "Masterclass", "prev": "Diapositiva anterior", "next": "Diapositiva siguiente", "t.h": "Masterclass APRS", "t.sub": "Mensajes", "en.h": "Mensajes", "en.2": "Fin de esta parte", "kd.msg": "Mensaje", "kd.ack": "Ack", "mc.flag": "Parte de una serie", "mc.h": "Masterclass de NeoAPRS", "mc.lead": "Cómo llega un mensaje a una estación y cómo sabes que llegó.", "mc.lang": "Idioma", "mc.p1": "Parte 1: Lo básico", "mc.p2": "Parte 2: El PATH", "mc.p3": "Mensajes", "mc.p4": "Correo", "am.1": "De una estación a otra", "am.2": "Los demás también lo oyen, pero no es para ellos", "am.h": "Un mensaje", "ak.h": "El ack", "n.msg": "un mensaje para {0}", "n.ack": "{0} responde con un ack", "n.done": "{0}: el mensaje 7 ha llegado", "ta.1": "NeoAPRS lo intenta hasta 4 veces", "ta.h": "Sin ack: otra vez", "la.1": "El mensaje llegó, el ack no", "la.2": "Puede que el mensaje sí llegara", "la.h": "Un ack perdido", "sh.1": "caracteres por mensaje", "sh.h": "Corto", "in.1": "La pestaña Mensajes", "in.2": "Una línea por estación", "in.3": "Escribe aquí y pulsa Enviar", "in.h": "En NeoAPRS", "dl.1": "La marca: el ack ha vuelto", "dl.2": "Debajo: el camino del mensaje", "dl.h": "Con acuse", "tw.1": "El primer intento no tuvo ack", "tw.2": "El segundo sí", "tw.h": "Enviado dos veces", "fl.1": "4 intentos y ningún ack", "fl.2": "Reintentar lo envía otra vez", "fl.h": "Sin respuesta", "rm.1": "La estación a la que escribes", "rx.you": "Tú", "rm.2": "Q1ABC-9, en Helsinki", "rm.3": "Dos digipeaters en medio", "rm.h": "Un ejemplo real", "wr.1": "Abre la conversación con OH2GBA", "wr.2": "Escribe el texto", "wr.3": "Pulsa Enviar", "wr.h": "Ejemplo: escribir", "ar.1": "TÚ ENVÍAS", "ar.2": "LOS DIGIPEATERS LO REPITEN", "ar.3": "OH2GBA tiene tu mensaje", "ar.h": "Ejemplo: en el aire", "bk.1": "OH2GBA RESPONDE", "bk.2": "LOS DIGIPEATERS LO DEVUELVEN", "bk.3": "Aparece la marca: con acuse", "bk.h": "Ejemplo: el ack"};
STR["fi"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "prev": "Edellinen dia", "next": "Seuraava dia", "t.h": "Masterclass APRS", "t.sub": "Viestit", "en.h": "Viestit", "en.2": "Tämä osa päättyy", "kd.msg": "Viesti", "kd.ack": "Ack", "mc.flag": "Osa sarjaa", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Miten viesti löytää yhden aseman ja mistä tiedät, että se tuli perille.", "mc.lang": "Kieli", "mc.p1": "Osa 1: Perusteet", "mc.p2": "Osa 2: PATH", "mc.p3": "Viestit", "mc.p4": "Sähköposti", "am.1": "Yhdeltä asemalta yhdelle asemalle", "am.2": "Muut kuulevat sen, mutta se ei ole heille", "am.h": "Viesti", "ak.h": "Kuittaus: ack", "n.msg": "viesti asemalle {0}", "n.ack": "{0} kuittaa: ack", "n.done": "{0}: viesti 7 on perillä", "ta.1": "NeoAPRS yrittää enintään 4 kertaa", "ta.h": "Ei ackia: uusi yritys", "la.1": "Viesti tuli perille, ack ei", "la.2": "Viesti on silti voinut mennä perille", "la.h": "Kadonnut ack", "sh.1": "merkkiä yhdessä viestissä", "sh.h": "Lyhyt", "in.1": "Viestit-välilehti", "in.2": "Oma rivi kullekin asemalle", "in.3": "Kirjoita tähän, paina Lähetä", "in.h": "NeoAPRS:ssä", "dl.1": "Väkänen: ack tuli takaisin", "dl.2": "Alla: viestin kulkema reitti", "dl.h": "Kuitattu", "tw.1": "Ensimmäinen yritys: ack ei tullut", "tw.2": "Toinen yritys: ack tuli", "tw.h": "Lähetetty kahdesti", "fl.1": "4 yritystä, ack ei tullut", "fl.2": "Yritä uudelleen lähettää sen", "fl.h": "Ei vastausta", "rm.1": "Asema, jolle kirjoitat", "rx.you": "Sinä", "rm.2": "Q1ABC-9, Helsingissä", "rm.3": "Välissä kaksi digipeateria", "rm.h": "Todellinen esimerkki", "wr.1": "Avaa keskustelu OH2GBA:n kanssa", "wr.2": "Kirjoita teksti", "wr.3": "Paina Lähetä", "wr.h": "Esimerkki: kirjoitus", "ar.1": "LÄHETÄT", "ar.2": "DIGIPEATERIT TOISTAVAT SEN", "ar.3": "OH2GBA sai viestisi", "ar.h": "Esimerkki: taajuudella", "bk.1": "OH2GBA VASTAA", "bk.2": "DIGIPEATERIT TOISTAVAT SEN TAKAISIN", "bk.3": "Väkänen ilmestyy: kuitattu", "bk.h": "Esimerkki: ack"};
STR["fr"]={"title": "Masterclass NeoAPRS", "brand": "Masterclass", "prev": "Diapositive précédente", "next": "Diapositive suivante", "t.h": "Masterclass APRS", "t.sub": "Messages", "en.h": "Messages", "en.2": "Fin de cette partie", "kd.msg": "Message", "kd.ack": "Ack", "mc.flag": "Fait partie d'une série", "mc.h": "Masterclass NeoAPRS", "mc.lead": "Comment un message atteint une station, et comment savoir qu'il est arrivé.", "mc.lang": "Langue", "mc.p1": "Partie 1 : Les bases", "mc.p2": "Partie 2 : Le PATH", "mc.p3": "Messages", "mc.p4": "E-mail", "am.1": "D'une station à une autre station", "am.2": "D'autres l'entendent, mais ce n'est pas pour eux", "am.h": "Un message", "ak.h": "L'ack", "n.msg": "un message pour {0}", "n.ack": "{0} répond par un ack", "n.done": "{0} : le message 7 est arrivé", "ta.1": "NeoAPRS essaie jusqu'à 4 fois", "ta.h": "Pas d'ack : on réessaie", "la.1": "Le message est arrivé, l'ack non", "la.2": "Le message a pu arriver quand même", "la.h": "Un ack perdu", "sh.1": "caractères par message", "sh.h": "Court", "in.1": "L'onglet Messages", "in.2": "Une ligne par station", "in.3": "Écrivez ici, puis Envoyer", "in.h": "Dans NeoAPRS", "dl.1": "La coche : l'ack est revenu", "dl.2": "Dessous : le trajet du message", "dl.h": "Accusé reçu", "tw.1": "Le premier essai : pas d'ack", "tw.2": "Le deuxième : ack reçu", "tw.h": "Envoyé deux fois", "fl.1": "4 essais, et aucun ack", "fl.2": "Réessayer le renvoie", "fl.h": "Pas de réponse", "rm.1": "La station à qui vous écrivez", "rx.you": "Vous", "rm.2": "Q1ABC-9, à Helsinki", "rm.3": "Deux digipeaters entre les deux", "rm.h": "Un exemple réel", "wr.1": "Ouvrez la conversation avec OH2GBA", "wr.2": "Écrivez le texte", "wr.3": "Appuyez sur Envoyer", "wr.h": "Exemple : écrire", "ar.1": "VOUS ENVOYEZ", "ar.2": "LES DIGIPEATERS LE RELAIENT", "ar.3": "OH2GBA a votre message", "ar.h": "Exemple : sur l'air", "bk.1": "OH2GBA RÉPOND", "bk.2": "LES DIGIPEATERS RELAIENT LA RÉPONSE", "bk.3": "La coche apparaît : accusé reçu", "bk.h": "Exemple : l'ack"};
STR["it"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "prev": "Diapositiva precedente", "next": "Diapositiva successiva", "t.h": "Masterclass APRS", "t.sub": "Messaggi", "en.h": "Messaggi", "en.2": "Fine di questa parte", "kd.msg": "Messaggio", "kd.ack": "Ack", "mc.flag": "Parte di una serie", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Come un messaggio raggiunge una stazione, e come sai che è arrivato.", "mc.lang": "Lingua", "mc.p1": "Parte 1: Le basi", "mc.p2": "Parte 2: Il PATH", "mc.p3": "Messaggi", "mc.p4": "Email", "am.1": "Da una stazione a un’altra", "am.2": "Anche altri lo sentono, ma non è per loro", "am.h": "Un messaggio", "ak.h": "L’ack", "n.msg": "un messaggio per {0}", "n.ack": "{0} risponde con un ack", "n.done": "{0}: il messaggio 7 è arrivato", "ta.1": "NeoAPRS prova fino a 4 volte", "ta.h": "Nessun ack: si riprova", "la.1": "Il messaggio è arrivato, l’ack no", "la.2": "Il messaggio può essere arrivato lo stesso", "la.h": "Un ack perso", "sh.1": "caratteri in un messaggio", "sh.h": "Breve", "in.1": "La scheda Messaggi", "in.2": "Una riga per ogni stazione", "in.3": "Scrivi qui, premi Invia", "in.h": "In NeoAPRS", "dl.1": "La spunta: l’ack è tornato", "dl.2": "Sotto: la strada del messaggio", "dl.h": "Confermato", "tw.1": "Il primo tentativo: nessun ack", "tw.2": "Il secondo sì", "tw.h": "Inviato due volte", "fl.1": "4 tentativi, nessun ack", "fl.2": "Riprova lo invia di nuovo", "fl.h": "Nessuna risposta", "rm.1": "La stazione a cui scrivi", "rx.you": "Tu", "rm.2": "Q1ABC-9, a Helsinki", "rm.3": "Due digipeater in mezzo", "rm.h": "Un esempio reale", "wr.1": "Apri la conversazione con OH2GBA", "wr.2": "Scrivi il testo", "wr.3": "Premi Invia", "wr.h": "Esempio: scrivere", "ar.1": "TU INVII", "ar.2": "I DIGIPEATER LO RIPETONO", "ar.3": "OH2GBA ha il tuo messaggio", "ar.h": "Esempio: via radio", "bk.1": "OH2GBA RISPONDE", "bk.2": "I DIGIPEATER LO RIPORTANO INDIETRO", "bk.3": "Appare la spunta: confermato", "bk.h": "Esempio: l’ack"};
STR["ja"]={"title": "NeoAPRS マスタークラス", "brand": "マスタークラス", "prev": "前のスライド", "next": "次のスライド", "t.h": "APRS マスタークラス", "t.sub": "メッセージ編", "en.h": "メッセージ編", "en.2": "このパートはおわり", "kd.msg": "メッセージ", "kd.ack": "Ack", "mc.flag": "シリーズ講座", "mc.h": "NeoAPRS マスタークラス", "mc.lead": "1つの局にメッセージを届けるしくみと、届いたことの確かめ方。", "mc.lang": "言語", "mc.p1": "第1部：基礎編", "mc.p2": "第2部：PATH編", "mc.p3": "メッセージ編", "mc.p4": "メール編", "am.1": "1つの局から1つの局へ", "am.2": "他の局にも聞こえますが、宛先ではありません", "am.h": "メッセージとは", "ak.h": "ack（受信確認）", "n.msg": "{0}宛てのメッセージ", "n.ack": "{0}がackで応答", "n.done": "{0}: メッセージ7が届きました", "ta.1": "NeoAPRSは最大4回送ります", "ta.h": "ackがなければ再送", "la.1": "メッセージは届いたが、ackが届かなかった", "la.2": "メッセージは届いているかもしれません", "la.h": "失われたack", "sh.1": "文字まで（メッセージ1通）", "sh.h": "短く", "in.1": "メッセージタブ", "in.2": "1局につき1行", "in.3": "ここに書いて、送信を押す", "in.h": "NeoAPRSでは", "dl.1": "チェックマーク: ackが返ってきた", "dl.2": "その下: メッセージが通った経路", "dl.h": "応答確認あり", "tw.1": "1回目はackなし", "tw.2": "2回目でackあり", "tw.h": "2回送信", "fl.1": "4回送っても、ackなし", "fl.2": "「再送」でもう一度送ります", "fl.h": "応答なし", "rm.1": "メッセージを送る相手の局", "rx.you": "あなた", "rm.2": "Q1ABC-9、ヘルシンキ", "rm.3": "間にデジピーターが2局", "rm.h": "実際の例", "wr.1": "OH2GBAとの会話を開く", "wr.2": "本文を書く", "wr.3": "送信を押す", "wr.h": "例: 書く", "ar.1": "あなたが送信", "ar.2": "デジピーターが中継", "ar.3": "OH2GBAにメッセージが届いた", "ar.h": "例: 電波で", "bk.1": "OH2GBAが応答", "bk.2": "デジピーターが中継して返す", "bk.3": "チェックマークが付く: 応答確認あり", "bk.h": "例: ack"};
STR["nl"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "prev": "Vorige dia", "next": "Volgende dia", "t.h": "Masterclass APRS", "t.sub": "Berichten", "en.h": "Berichten", "en.2": "Einde van dit deel", "kd.msg": "Bericht", "kd.ack": "Ack", "mc.flag": "Deel van een serie", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Hoe een bericht één station bereikt, en hoe je weet dat het aankwam.", "mc.lang": "Taal", "mc.p1": "Deel 1: De basis", "mc.p2": "Deel 2: Het PATH", "mc.p3": "Berichten", "mc.p4": "E-mail", "am.1": "Van één station naar één station", "am.2": "Anderen horen het ook, maar het is niet voor hen", "am.h": "Een bericht", "ak.h": "De ack", "n.msg": "een bericht aan {0}", "n.ack": "{0} antwoordt met een ack", "n.done": "{0}: bericht 7 is aangekomen", "ta.1": "NeoAPRS probeert het tot 4 keer", "ta.h": "Geen ack: nog eens", "la.1": "Het bericht kwam aan, de ack niet", "la.2": "Het bericht kan dus toch aangekomen zijn", "la.h": "Een verloren ack", "sh.1": "tekens in één bericht", "sh.h": "Kort", "in.1": "Het tabblad Berichten", "in.2": "Eén regel per station", "in.3": "Typ hier, dan Verzenden", "in.h": "In NeoAPRS", "dl.1": "Het vinkje: de ack is terug", "dl.2": "Daaronder: de weg van het bericht", "dl.h": "Bevestigd", "tw.1": "De eerste poging kreeg geen ack", "tw.2": "De tweede wel", "tw.h": "Tweemaal verzonden", "fl.1": "4 pogingen, en geen ack", "fl.2": "Opnieuw stuurt het weer", "fl.h": "Geen antwoord", "rm.1": "Het station waar je naar schrijft", "rx.you": "Jij", "rm.2": "Q1ABC-9, in Helsinki", "rm.3": "Twee digipeaters ertussen", "rm.h": "Een echt voorbeeld", "wr.1": "Open het gesprek met OH2GBA", "wr.2": "Schrijf de tekst", "wr.3": "Druk op Verzenden", "wr.h": "Voorbeeld: schrijven", "ar.1": "JIJ ZENDT", "ar.2": "DE DIGIPEATERS HERHALEN HET", "ar.3": "OH2GBA heeft je bericht", "ar.h": "Voorbeeld: in de lucht", "bk.1": "OH2GBA ANTWOORDT", "bk.2": "DE DIGIPEATERS HERHALEN HET TERUG", "bk.3": "Het vinkje verschijnt: bevestigd", "bk.h": "Voorbeeld: de ack"};
STR["pt-BR"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "prev": "Slide anterior", "next": "Próximo slide", "t.h": "Masterclass APRS", "t.sub": "Mensagens", "en.h": "Mensagens", "en.2": "Fim desta parte", "kd.msg": "Mensagem", "kd.ack": "Ack", "mc.flag": "Parte de uma série", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Como uma mensagem chega a uma estação, e como saber que chegou.", "mc.lang": "Idioma", "mc.p1": "Parte 1: O básico", "mc.p2": "Parte 2: O PATH", "mc.p3": "Mensagens", "mc.p4": "E-mail", "am.1": "De uma estação para outra", "am.2": "Outros também ouvem, mas não é para eles", "am.h": "Uma mensagem", "ak.h": "O ack", "n.msg": "uma mensagem para {0}", "n.ack": "{0} responde com um ack", "n.done": "{0}: a mensagem 7 chegou", "ta.1": "O NeoAPRS tenta até 4 vezes", "ta.h": "Sem ack: tenta de novo", "la.1": "A mensagem chegou, o ack não", "la.2": "A mensagem pode ter chegado mesmo assim", "la.h": "Um ack perdido", "sh.1": "caracteres em uma mensagem", "sh.h": "Curta", "in.1": "A aba Mensagens", "in.2": "Uma linha para cada estação", "in.3": "Escreva aqui, aperte Enviar", "in.h": "No NeoAPRS", "dl.1": "O tique: o ack voltou", "dl.2": "Embaixo: o caminho da mensagem", "dl.h": "Confirmada", "tw.1": "A 1ª tentativa ficou sem ack", "tw.2": "A segunda recebeu", "tw.h": "Enviada duas vezes", "fl.1": "4 tentativas, e nenhum ack", "fl.2": "Tentar de novo a reenvia", "fl.h": "Sem resposta", "rm.1": "A estação para quem você escreve", "rx.you": "Você", "rm.2": "Q1ABC-9, em Helsinque", "rm.3": "Dois digipeaters no meio", "rm.h": "Um exemplo real", "wr.1": "Abra a conversa com OH2GBA", "wr.2": "Escreva o texto", "wr.3": "Aperte Enviar", "wr.h": "Exemplo: escrever", "ar.1": "VOCÊ ENVIA", "ar.2": "OS DIGIPEATERS REPETEM", "ar.3": "OH2GBA recebeu sua mensagem", "ar.h": "Exemplo: no ar", "bk.1": "OH2GBA RESPONDE", "bk.2": "OS DIGIPEATERS REPETEM DE VOLTA", "bk.3": "Aparece o tique: confirmada", "bk.h": "Exemplo: o ack"};
function detectLang(){const have=["en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR"],want=[new URLSearchParams(location.search).get("lang"),...(navigator.languages||[navigator.language])];
 for(const w of want){if(!w)continue;const l=w.toLowerCase();const e=have.find(h=>h.toLowerCase()===l)||have.find(h=>h.toLowerCase().split("-")[0]===l.split("-")[0]);if(e)return e}return"en"}
let LANG=detectLang();
const words=k=>(STR[LANG]||STR.en)[k]??STR.en[k];
const t=(k,...a)=>words(k).replace(/\{(\d)\}/g,(m,i)=>`<tspan class="hot">${a[i]}</tspan>`);
function translate(){document.documentElement.lang=STR[LANG]?LANG:"en";document.title=words("title");
 document.querySelectorAll("[data-t]").forEach(e=>e.textContent=words(e.dataset.t));
 document.querySelectorAll("[data-t-aria]").forEach(e=>e.setAttribute("aria-label",words(e.dataset.tAria)))}
translate();
const $=id=>document.getElementById(id),Y=318;
// a text that changes fades out, changes and fades back in; the same everywhere
// the packet goes out at once when the loop starts again, then comes back in at the sender
function vanish(el){if(calm.matches)return;el.style.transition="none";el.classList.add("soft","out");void el.getBoundingClientRect();el.style.transition="";clearTimeout(el._v);el._v=setTimeout(()=>el.classList.remove("out"),450)}
const calm=matchMedia("(prefers-reduced-motion: reduce)");
function swap(el,change,soft,key){if(soft&&key!==undefined&&el._k===key)return;el._k=key;
 if(!soft||calm.matches){clearTimeout(el._t);el.classList.remove("out");change();return}
 el.classList.add("soft","out");clearTimeout(el._t);el._t=setTimeout(()=>{change();el.classList.remove("out")},350)}
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
// a travelling page: each part says how long, where the packet is (from, to), what it says, who sends, the line under it
function travelPage(cfg){const sl=document.querySelector(cfg.sel).closest("section"),$$=i=>sl.querySelector("#"+i+cfg.suf);const T={part:0,began:0,w:150};
 function enter(i,sf){T.part=i;T.began=performance.now();const s=cfg.parts[i];if(i===0&&sf)vanish($$("pk"));
  swap($$("pktext"),()=>{$$("pktext").textContent=s.p;T.w=($$("pktext").getComputedTextLength()||120)+32;$$("pkbox").setAttribute("x",-T.w/2);$$("pkbox").setAttribute("width",T.w)},sf,s.p);
  swap($$("note"),()=>{$$("note").innerHTML=s.note?t(...s.note):""},sf,JSON.stringify(s.note));
  cfg.waves.forEach((w,j)=>$$(w).classList.toggle("on",s.send===j));
  cfg.reach.forEach((r,j)=>$$(r).classList.toggle("on",s.send===j||(!!s.heard&&j===cfg.reach.length-1)));
  $$("ok").classList.toggle("on",!!s.heard)}
 function frame(now){if(!sl.hidden){const s=cfg.parts[T.part],u=Math.min(1,(now-T.began)/s.ms),x=cfg.X[s.a]+(cfg.X[s.b]-cfg.X[s.a])*ease(u);
  $$("pk").setAttribute("transform",`translate(${Math.max(T.w/2+10,Math.min(850-T.w/2,x))} ${Y})`);if(u>=1)enter((T.part+1)%cfg.parts.length,true)}
  requestAnimationFrame(frame)}
 requestAnimationFrame(frame);sl.__enter=enter;sl.__ms=cfg.parts.reduce((a,x)=>a+x.ms,0)}
// a message over, its ack back
travelPage({sel:"#ttlak",suf:"_a",X:[150,710],waves:["w0","w1"],reach:["r0","r1"],parts:[
 {ms:1300,a:0,b:0,p:":Q8FAR    :Hello{7",send:0,note:["n.msg","Q8FAR"]},{ms:1500,a:0,b:1,p:":Q8FAR    :Hello{7",send:0,note:["n.msg","Q8FAR"]},
 {ms:1300,a:1,b:1,p:":Q1ABC-9  :ack7",send:1,note:["n.ack","Q8FAR"]},{ms:1500,a:1,b:0,p:":Q1ABC-9  :ack7",send:1,note:["n.ack","Q8FAR"]},
 {ms:2700,a:0,b:0,p:":Q1ABC-9  :ack7",send:-1,heard:1,note:["n.done","ack7"]}]});
// a text that is too wide for its page (a long translation) gets a smaller size, never more than it needs
function fitText(sl){const sv=sl.querySelector('svg[viewBox="0 0 860 400"]');if(!sv)return;const R=sv.getBoundingClientRect();if(!R.width)return;const u=R.width/860;
 sv.querySelectorAll("text").forEach(t=>{if(t.closest("[id^=pk_]"))return;
  if(t._fs===undefined)t._fs=t.style.fontSize;else t.style.fontSize=t._fs;
  const b=t.getBoundingClientRect();if(!b.width)return;const l=(b.left-R.left)/u,r=(b.right-R.left)/u;if(l>=4&&r<=856)return;
  const x=Number(t.getAttribute("x")||0),a=t.getAttribute("text-anchor"),avail=a==="middle"?2*Math.min(x-4,856-x):a==="end"?x-4:856-l,w=r-l;
  if(avail<=0||w<=avail)return;t.style.fontSize=(parseFloat(getComputedStyle(t).fontSize)*avail/w*.98)+"px"})}
// the slides
const slides=[...document.querySelectorAll("[data-slide]")];let at=0,ticks=[];
// Next waits until a page's animation has run once; a page already seen lets go at once
const seen=new Set();
function playMs(sl){const at=[...sl.querySelectorAll(".step")].map(x=>Number(x.dataset.at));
 return Math.max(at.length?450+750*Math.max(...at):0,sl.__ms||0)}
function waitNext(){const last=at===slides.length-1,sl=slides[at],b=$("next");b.disabled=last||!seen.has(sl);
 if(!last&&b.disabled)ticks.push(setTimeout(()=>{seen.add(sl);b.disabled=false},playMs(sl)));else seen.add(sl)}
function open(n){at=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.hidden=i!==at);
 $("no").textContent=`${at+1} / ${slides.length}`;$("prev").disabled=at===0;
 ticks.forEach(clearTimeout);ticks=[];waitNext();
 const steps=[...slides[at].querySelectorAll(".step")];steps.forEach(s=>s.classList.remove("on"));
 const big=slides[at].querySelector(".big");if(big){big.classList.remove("focus");big.querySelectorAll(".part").forEach(p=>p.classList.remove("hot"))}
 steps.forEach(s=>ticks.push(setTimeout(()=>{s.classList.add("on");
  if(s.dataset.hl){big.classList.add("focus");big.querySelectorAll(".part").forEach(p=>p.classList.toggle("hot",p.id===s.dataset.hl))}},150+750*Number(s.dataset.at))));
 if(big){const end=150+750*(Math.max(...steps.map(x=>Number(x.dataset.at)))+3);ticks.push(setTimeout(()=>big.classList.remove("focus"),end))}
 if(slides[at].__enter)slides[at].__enter(0);
 fitText(slides[at])}
$("prev").onclick=()=>open(at-1);$("next").onclick=()=>open(at+1);
addEventListener("keydown",e=>{if(e.key==="ArrowRight"&&!$("next").disabled)open(at+1);if(e.key==="ArrowLeft")open(at-1)});
open(Number(location.hash.slice(1)||1)-1);

const toLang=typeof setLang==="function"?c=>{setLang(c);mark();history.replaceState(null,"",location.pathname+"?lang="+c)}:c=>location.replace(location.pathname+"?lang="+c+"#"+(at+1));
document.querySelectorAll(".langs [data-lang]").forEach(b=>{b.onclick=()=>toLang(b.dataset.lang)});
function mark(){document.querySelectorAll(".langs [data-lang]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.lang===LANG)));
 document.querySelectorAll(".parts a").forEach(a=>a.setAttribute("href",a.dataset.to+"?lang="+LANG))}
mark();
