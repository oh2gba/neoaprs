document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});

// all words the viewer reads live here, one block per language; calls, paths and packets are data and stay in the slides
const STR={en:{
 "title": "NeoAPRS Masterclass",
 "brand": "Masterclass",
 "mc.flag": "Part 2 of a series",
 "mc.h": "NeoAPRS Masterclass",
 "mc.lead": "How the PATH takes a packet from digipeater to digipeater.",
 "mc.lang": "Language",
 "mc.p1": "Part 1: The basics",
 "mc.p2": "Part 2: The PATH",
 "mc.p3": "Messages",
 "mc.p4": "E-mail",
 "prev": "Previous slide",
 "next": "Next slide",
 "t.h": "Masterclass APRS",
 "t.sub": "The PATH",
 "u.2": "A deep dive",
 "v.h": "Direct or repeated",
 "v.1": "Directly",
 "v.2": "Repeated",
 "v.3": "Repeated several times",
 "pk.h": "APRS packet",
 "bk.via.1": "Digipeater",
 "bk.via.2": "via PATH",
 "q.6": "Weather",
 "en.h": "The PATH",
 "en.2": "End of part two",
 "p.who": "Who sent it",
 "p.what": "What sent it",
 "p.how": "How it travels",
 "p.says": "Information field",
 "p.kind": "What kind of data",
 "w.h": "Example: WIDE1-1",
 "g.h": "WIDE1 and WIDE2",
 "g.1": "Fill-in digipeater",
 "g.1b": "Local, short range",
 "g.2": "Wide-area digipeater",
 "g.2b": "Good location, wide coverage",
 "w.any": "Generic alias",
 "w.once": "Digipeater role: fill-in",
 "w.left": "Remaining hop count: 1",
 "r1.h": "Example: WIDE1-1",
 "z.h": "Example: WIDE2-2",
 "z.2": "Digipeater role: wide-area",
 "z.3": "Remaining hop count: 2",
 "q.4": "Object",
 "q.1": "Status",
 "q.2": "Position",
 "q.3": "Message",
 "t2.h": "Two ways to set the PATH",
 "t2.1": "Generic alias",
 "t2.2": "Specific digipeater names",
 "sg.h": "Generic digipeating: WIDEn-N",
 "sg.2": "No prior knowledge of the network is needed",
 "ss.h": "Specific digipeaters: manual routing",
 "ss.2": "Prior knowledge of the network is needed",
 "tr.h": "The PATH leaves a trail",
 "tr.1": "The PATH is rewritten while the packet travels",
 "tr.2": "leaving a trail",
 "st.1": "Example: Q2DIG-2",
 "st.2": "Example: Q2DIG-2,Q5DIG-3",
 "n.names": "the PATH names {0}",
 "n.names2": "the PATH names {0}, then {1}",
 "mx.h": "Example: Q2DIG-2,WIDE2-2",
 "mx.s": "Specific digipeater and generic alias",
 "mx.2": "Both can be in the same PATH",
 "mi.h": "Example: WIDE1-1,WIDE2-1",
 "n.mix": "{0} first, then {1}",
 "ww.h": "Who repeats what",
 "sk.h": "Example: WIDE2-1",
 "n.skip": "{0}: a fill-in digipeater does not repeat it",
 "n.repeated": "{0} repeated it",
 "sr.h": "Sent and received",
 "sr.1": "SENT",
 "sr.2": "RECEIVED",
 "u2.h": "Leaving the trail",
 "u2.1": "The trail: who repeated it",
 "u2.2": "Who is transmitting now",
 "r2.h": "Example: WIDE2-2",
 "k.digi": "DIGIPEATER",
 "k.other": "ANOTHER STATION",
 "k.left": "REMAINING HOP COUNT",
 "n.once": "{0}: any fill-in digipeater may repeat it",
 "n.swap": "the digipeater address replaces {0}",
 "n.twice": "{0}: any wide-area digipeater may repeat it",
 "n.first": "the first digipeater inserts {0}, remaining hop count 1",
 "n.second": "the second digipeater replaces WIDE2-1 with {0}, remaining hop count 0",
}};
STR["de"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Teil 2 einer Reihe", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Wie der PATH ein Paket von Digipeater zu Digipeater führt.", "mc.lang": "Sprache", "mc.p1": "Teil 1: Die Grundlagen", "mc.p2": "Teil 2: Der PATH", "prev": "Vorherige Folie", "next": "Nächste Folie", "t.h": "Masterclass APRS", "t.sub": "Der PATH", "u.2": "Im Detail", "v.h": "Direkt oder wiederholt", "v.1": "Direkt", "v.2": "Wiederholt", "v.3": "Mehrfach wiederholt", "pk.h": "APRS-Paket", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Wetter", "en.h": "Der PATH", "en.2": "Ende von Teil zwei", "p.who": "Wer gesendet hat", "p.what": "Womit gesendet wurde", "p.how": "Welchen Weg es nimmt", "p.says": "Information field", "p.kind": "Was für Daten", "w.h": "Beispiel: WIDE1-1", "g.h": "WIDE1 und WIDE2", "g.1": "Fill-in-Digipeater", "g.1b": "Lokal, kurze Reichweite", "g.2": "Wide-Digipeater", "g.2b": "Guter Standort, große Reichweite", "w.any": "Allgemeiner Alias", "w.once": "Digipeater-Typ: Fill-in", "w.left": "Verbleibende Sprünge: 1", "r1.h": "Beispiel: WIDE1-1", "z.h": "Beispiel: WIDE2-2", "z.2": "Digipeater-Typ: Wide", "z.3": "Verbleibende Sprünge: 2", "q.4": "Objekt", "q.1": "Status", "q.2": "Position", "q.3": "Nachricht", "t2.h": "Zwei Wege, den PATH festzulegen", "t2.1": "Allgemeiner Alias", "t2.2": "Namen bestimmter Digipeater", "sg.h": "Allgemeines Digipeating: WIDEn-N", "sg.2": "Man muss das Netz nicht kennen", "ss.h": "Bestimmte Digipeater: manuelles Routing", "ss.2": "Man muss das Netz kennen", "tr.h": "Der PATH hinterlässt eine Spur", "tr.1": "Der PATH wird unterwegs umgeschrieben", "tr.2": "und hinterlässt eine Spur", "st.1": "Beispiel: Q2DIG-2", "st.2": "Beispiel: Q2DIG-2,Q5DIG-3", "n.names": "im PATH steht {0}", "n.names2": "im PATH steht {0}, dann {1}", "mx.h": "Beispiel: Q2DIG-2,WIDE2-2", "mx.s": "Bestimmter Digipeater und allgemeiner Alias", "mx.2": "Beides im selben PATH möglich", "mi.h": "Beispiel: WIDE1-1,WIDE2-1", "n.mix": "erst {0}, dann {1}", "ww.h": "Wer wiederholt was", "sk.h": "Beispiel: WIDE2-1", "n.skip": "{0}: ein Fill-in-Digipeater wiederholt es nicht", "n.repeated": "{0} hat es wiederholt", "sr.h": "Gesendet und empfangen", "sr.1": "GESENDET", "sr.2": "EMPFANGEN", "u2.h": "Spuren im PATH", "u2.1": "Die Spur: wer es wiederholt hat", "u2.2": "Wer gerade sendet", "r2.h": "Beispiel: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "ANDERE STATION", "k.left": "VERBLEIBENDE SPRÜNGE", "n.once": "{0}: jeder Fill-in-Digipeater darf es wiederholen", "n.swap": "das Rufzeichen des Digipeaters ersetzt {0}", "n.twice": "{0}: jeder Wide-Digipeater darf es wiederholen", "n.first": "der erste Digipeater fügt {0} ein, noch 1 Sprung", "n.second": "der zweite Digipeater ersetzt WIDE2-1 durch {0}, keine Sprünge mehr"};
STR["es"]={"title": "Masterclass de NeoAPRS", "brand": "Masterclass", "mc.flag": "Parte 2 de una serie", "mc.h": "Masterclass de NeoAPRS", "mc.lead": "Cómo el PATH lleva un paquete de digipeater en digipeater.", "mc.lang": "Idioma", "mc.p1": "Parte 1: Lo básico", "mc.p2": "Parte 2: El PATH", "prev": "Diapositiva anterior", "next": "Diapositiva siguiente", "t.h": "Masterclass APRS", "t.sub": "El PATH", "u.2": "A fondo", "v.h": "Directo o repetido", "v.1": "Directo", "v.2": "Repetido", "v.3": "Repetido varias veces", "pk.h": "Paquete APRS", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Meteorología", "en.h": "El PATH", "en.2": "Fin de la segunda parte", "p.who": "Quién lo envió", "p.what": "Con qué se envió", "p.how": "Por dónde viaja", "p.says": "Information field", "p.kind": "Qué tipo de datos", "w.h": "Ejemplo: WIDE1-1", "g.h": "WIDE1 y WIDE2", "g.1": "Digipeater de relleno", "g.1b": "Local, de corto alcance", "g.2": "Digipeater de amplia cobertura", "g.2b": "Buen emplazamiento, gran alcance", "w.any": "Alias genérico", "w.once": "Tipo de digipeater: relleno", "w.left": "Saltos restantes: 1", "r1.h": "Ejemplo: WIDE1-1", "z.h": "Ejemplo: WIDE2-2", "z.2": "Tipo de digipeater: amplia cobertura", "z.3": "Saltos restantes: 2", "q.4": "Objeto", "q.1": "Estado", "q.2": "Posición", "q.3": "Mensaje", "t2.h": "Dos formas de definir el PATH", "t2.1": "Alias genérico", "t2.2": "Nombres de digipeaters concretos", "sg.h": "Alias genérico: WIDEn-N", "sg.2": "No hace falta conocer la red", "ss.h": "Digipeaters concretos: ruta manual", "ss.2": "Hace falta conocer la red", "tr.h": "El PATH deja un rastro", "tr.1": "El PATH se reescribe mientras el paquete viaja", "tr.2": "y deja un rastro", "st.1": "Ejemplo: Q2DIG-2", "st.2": "Ejemplo: Q2DIG-2,Q5DIG-3", "n.names": "el PATH incluye {0}", "n.names2": "el PATH incluye {0} y luego {1}", "mx.h": "Ejemplo: Q2DIG-2,WIDE2-2", "mx.s": "Digipeater concreto y alias genérico", "mx.2": "Ambos pueden ir en el mismo PATH", "mi.h": "Ejemplo: WIDE1-1,WIDE2-1", "n.mix": "primero {0}, luego {1}", "ww.h": "Quién repite qué", "sk.h": "Ejemplo: WIDE2-1", "n.skip": "{0}: un digipeater de relleno no lo repite", "n.repeated": "{0} lo repitió", "sr.h": "Enviado y recibido", "sr.1": "ENVIADO", "sr.2": "RECIBIDO", "u2.h": "El rastro que deja", "u2.1": "El rastro: quién lo repitió", "u2.2": "Quién transmite ahora", "r2.h": "Ejemplo: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "OTRA ESTACIÓN", "k.left": "SALTOS RESTANTES", "n.once": "{0}: cualquier digipeater de relleno puede repetirlo", "n.swap": "el digipeater cambia {0} por su indicativo", "n.twice": "{0}: cualquier digipeater de amplia cobertura puede repetirlo", "n.first": "el primer digipeater añade {0}, queda 1 salto", "n.second": "el segundo digipeater cambia WIDE2-1 por {0}, no quedan saltos"};
STR["fi"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Sarjan 2. osa", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Miten PATH vie paketin digipeaterilta toiselle.", "mc.lang": "Kieli", "mc.p1": "Osa 1: Perusteet", "mc.p2": "Osa 2: PATH", "prev": "Edellinen dia", "next": "Seuraava dia", "t.h": "Masterclass APRS", "t.sub": "PATH", "u.2": "Syvemmälle", "v.h": "Suoraan vai toistettuna", "v.1": "Suoraan", "v.2": "Toistettuna", "v.3": "Monta kertaa toistettuna", "pk.h": "APRS-paketti", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Sää", "en.h": "PATH", "en.2": "Osa 2 päättyy", "p.who": "Kuka lähetti", "p.what": "Millä lähetettiin", "p.how": "Mitä reittiä", "p.says": "Information field", "p.kind": "Millaista tietoa", "w.h": "Esimerkki: WIDE1-1", "g.h": "WIDE1 ja WIDE2", "g.1": "Täydentävä digipeateri", "g.1b": "Paikallinen, lyhyt kantama", "g.2": "Laajan alueen digipeateri", "g.2b": "Hyvä paikka, laaja kuuluvuusalue", "w.any": "Yleinen alias", "w.once": "Toistaa: täydentävä digipeateri", "w.left": "Hyppyjä jäljellä: 1", "r1.h": "Esimerkki: WIDE1-1", "z.h": "Esimerkki: WIDE2-2", "z.2": "Toistaa: laajan alueen digipeateri", "z.3": "Hyppyjä jäljellä: 2", "q.4": "Kohde", "q.1": "Tilaviesti", "q.2": "Sijainti", "q.3": "Viesti", "t2.h": "Kaksi tapaa asettaa PATH", "t2.1": "Yleinen alias", "t2.2": "Nimetyt digipeaterit", "sg.h": "Yleinen alias: WIDEn-N", "sg.2": "Verkkoa ei tarvitse tuntea", "ss.h": "Nimetyt digipeaterit: reitti käsin", "ss.2": "Verkko pitää tuntea", "tr.h": "PATH jättää jäljen", "tr.1": "PATH muuttuu paketin matkan varrella", "tr.2": "ja siihen jää jälki", "st.1": "Esimerkki: Q2DIG-2", "st.2": "Esimerkki: Q2DIG-2,Q5DIG-3", "n.names": "PATH-kentässä on {0}", "n.names2": "PATH-kentässä on {0}, sitten {1}", "mx.h": "Esimerkki: Q2DIG-2,WIDE2-2", "mx.s": "Nimetty digipeateri ja yleinen alias", "mx.2": "Molemmat voivat olla samassa PATH-kentässä", "mi.h": "Esimerkki: WIDE1-1,WIDE2-1", "n.mix": "ensin {0}, sitten {1}", "ww.h": "Kuka toistaa mitä", "sk.h": "Esimerkki: WIDE2-1", "n.skip": "{0}: täydentävä digipeateri ei toista sitä", "n.repeated": "{0} toisti sen", "sr.h": "Lähetetty ja vastaanotettu", "sr.1": "LÄHETETTY", "sr.2": "VASTAANOTETTU", "u2.h": "Jälki jää", "u2.1": "Jälki: ketkä toistivat", "u2.2": "Kuka lähettää nyt", "r2.h": "Esimerkki: WIDE2-2", "k.digi": "DIGIPEATERI", "k.other": "TOINEN ASEMA", "k.left": "HYPPYJÄ JÄLJELLÄ", "n.once": "{0}: mikä tahansa täydentävä digipeateri voi toistaa sen", "n.swap": "{0} vaihtuu digipeaterin kutsuksi", "n.twice": "{0}: mikä tahansa laajan alueen digipeateri voi toistaa sen", "n.first": "ensimmäinen digipeateri lisää kutsunsa {0}, hyppyjä jäljellä 1", "n.second": "toinen digipeateri vaihtaa WIDE2-1:n tilalle {0}, hyppyjä jäljellä 0"};
STR["fr"]={"title": "Masterclass NeoAPRS", "brand": "Masterclass", "mc.flag": "Partie 2 d'une série", "mc.h": "Masterclass NeoAPRS", "mc.lead": "Comment le PATH mène un paquet de digipeater en digipeater.", "mc.lang": "Langue", "mc.p1": "Partie 1 : Les bases", "mc.p2": "Partie 2 : Le PATH", "prev": "Diapositive précédente", "next": "Diapositive suivante", "t.h": "Masterclass APRS", "t.sub": "Le PATH", "u.2": "Pour aller plus loin", "v.h": "Direct ou relayé", "v.1": "En direct", "v.2": "Relayé", "v.3": "Relayé plusieurs fois", "pk.h": "Paquet APRS", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Météo", "en.h": "Le PATH", "en.2": "Fin de la deuxième partie", "p.who": "Qui l'a envoyé", "p.what": "Quel appareil", "p.how": "Par où il passe", "p.says": "Information field", "p.kind": "Quel type de données", "w.h": "Exemple : WIDE1-1", "g.h": "WIDE1 et WIDE2", "g.1": "Digipeater de proximité", "g.1b": "Local, courte portée", "g.2": "Digipeater de point haut", "g.2b": "Bon emplacement, grande couverture", "w.any": "Alias générique", "w.once": "Rôle : digipeater de proximité", "w.left": "Sauts restants : 1", "r1.h": "Exemple : WIDE1-1", "z.h": "Exemple : WIDE2-2", "z.2": "Rôle : digipeater de point haut", "z.3": "Sauts restants : 2", "q.4": "Objet", "q.1": "Statut", "q.2": "Position", "q.3": "Message", "t2.h": "Deux façons de choisir le PATH", "t2.1": "Alias générique", "t2.2": "Digipeaters nommés", "sg.h": "Alias générique : WIDEn-N", "sg.2": "Pas besoin de connaître le réseau", "ss.h": "Digipeaters nommés : routage manuel", "ss.2": "Il faut connaître le réseau", "tr.h": "Le PATH laisse une trace", "tr.1": "Le PATH est réécrit en cours de route", "tr.2": "et laisse une trace", "st.1": "Exemple : Q2DIG-2", "st.2": "Exemple : Q2DIG-2,Q5DIG-3", "n.names": "le PATH désigne {0}", "n.names2": "le PATH désigne {0}, puis {1}", "mx.h": "Exemple : Q2DIG-2,WIDE2-2", "mx.s": "Digipeater nommé et alias générique", "mx.2": "Les deux peuvent être dans le même PATH", "mi.h": "Exemple : WIDE1-1,WIDE2-1", "n.mix": "{0} d'abord, puis {1}", "ww.h": "Qui relaie quoi", "sk.h": "Exemple : WIDE2-1", "n.skip": "{0} : un digipeater de proximité ne le relaie pas", "n.repeated": "{0} l'a relayé", "sr.h": "Envoyé et reçu", "sr.1": "ENVOYÉ", "sr.2": "REÇU", "u2.h": "La trace laissée", "u2.1": "La trace : qui l'a relayé", "u2.2": "Qui émet en ce moment", "r2.h": "Exemple : WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "AUTRE STATION", "k.left": "SAUTS RESTANTS", "n.once": "{0} : tout digipeater de proximité peut le relayer", "n.swap": "le digipeater remplace {0} par son indicatif", "n.twice": "{0} : tout digipeater de point haut peut le relayer", "n.first": "le premier digipeater insère {0}, il reste 1 saut", "n.second": "le deuxième digipeater remplace WIDE2-1 par {0}, il ne reste aucun saut"};
STR["it"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Parte 2 di una serie", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Come il PATH porta un pacchetto da un digipeater all’altro.", "mc.lang": "Lingua", "mc.p1": "Parte 1: Le basi", "mc.p2": "Parte 2: Il PATH", "prev": "Diapositiva precedente", "next": "Diapositiva successiva", "t.h": "Masterclass APRS", "t.sub": "Il PATH", "u.2": "Un approfondimento", "v.h": "Diretto o ripetuto", "v.1": "Diretto", "v.2": "Ripetuto", "v.3": "Ripetuto più volte", "pk.h": "Pacchetto APRS", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Meteo", "en.h": "Il PATH", "en.2": "Fine della seconda parte", "p.who": "Chi lo ha inviato", "p.what": "Cosa lo ha inviato", "p.how": "Come viaggia", "p.says": "Information field", "p.kind": "Che tipo di dati", "w.h": "Esempio: WIDE1-1", "g.h": "WIDE1 e WIDE2", "g.1": "Digipeater fill-in", "g.1b": "Locale, a corto raggio", "g.2": "Digipeater wide", "g.2b": "Buona posizione, ampia copertura", "w.any": "Alias generico", "w.once": "Tipo di digipeater: fill-in", "w.left": "Salti rimanenti: 1", "r1.h": "Esempio: WIDE1-1", "z.h": "Esempio: WIDE2-2", "z.2": "Tipo di digipeater: wide", "z.3": "Salti rimanenti: 2", "q.4": "Oggetto", "q.1": "Stato", "q.2": "Posizione", "q.3": "Messaggio", "t2.h": "Due modi di impostare il PATH", "t2.1": "Alias generico", "t2.2": "Nomi di digipeater specifici", "sg.h": "Alias generici: WIDEn-N", "sg.2": "Non serve conoscere la rete", "ss.h": "Digipeater specifici: instradamento manuale", "ss.2": "Serve conoscere la rete", "tr.h": "Il PATH lascia una traccia", "tr.1": "Il PATH viene riscritto mentre il pacchetto viaggia", "tr.2": "lasciando una traccia", "st.1": "Esempio: Q2DIG-2", "st.2": "Esempio: Q2DIG-2,Q5DIG-3", "n.names": "il PATH contiene {0}", "n.names2": "il PATH contiene {0}, poi {1}", "mx.h": "Esempio: Q2DIG-2,WIDE2-2", "mx.s": "Digipeater specifico e alias generico", "mx.2": "Entrambi possono stare nello stesso PATH", "mi.h": "Esempio: WIDE1-1,WIDE2-1", "n.mix": "prima {0}, poi {1}", "ww.h": "Chi ripete cosa", "sk.h": "Esempio: WIDE2-1", "n.skip": "{0}: un digipeater fill-in non lo ripete", "n.repeated": "{0} lo ha ripetuto", "sr.h": "Inviato e ricevuto", "sr.1": "INVIATO", "sr.2": "RICEVUTO", "u2.h": "Lasciare una traccia", "u2.1": "La traccia: chi lo ha ripetuto", "u2.2": "Chi sta trasmettendo ora", "r2.h": "Esempio: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "UN’ALTRA STAZIONE", "k.left": "SALTI RIMANENTI", "n.once": "{0}: qualsiasi digipeater fill-in può ripeterlo", "n.swap": "il digipeater mette il suo nominativo al posto di {0}", "n.twice": "{0}: qualsiasi digipeater wide può ripeterlo", "n.first": "il primo digipeater inserisce {0}, resta 1 salto", "n.second": "il secondo digipeater sostituisce WIDE2-1 con {0}, nessun salto rimasto"};
STR["ja"]={"title": "NeoAPRS マスタークラス", "brand": "マスタークラス", "mc.flag": "シリーズ第2部", "mc.h": "NeoAPRS マスタークラス", "mc.lead": "PATHがパケットをデジピーターからデジピーターへ運ぶしくみ。", "mc.lang": "言語", "mc.p1": "第1部：基礎編", "mc.p2": "第2部：PATH編", "prev": "前のスライド", "next": "次のスライド", "t.h": "APRS マスタークラス", "t.sub": "PATH編", "u.2": "じっくり解説", "v.h": "直接か中継か", "v.1": "直接", "v.2": "中継", "v.3": "多段中継", "pk.h": "APRSパケット", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "気象", "en.h": "PATH編", "en.2": "第2部おわり", "p.who": "誰が送ったか", "p.what": "どの機器で送ったか", "p.how": "どう伝わるか", "p.says": "Information field", "p.kind": "どんなデータか", "w.h": "例: WIDE1-1", "g.h": "WIDE1とWIDE2", "g.1": "フィルインデジピーター", "g.1b": "ローカル、狭い範囲", "g.2": "広域デジピーター", "g.2b": "好立地、広範囲をカバー", "w.any": "汎用エイリアス", "w.once": "デジピーターの役割: フィルイン", "w.left": "残りホップ数: 1", "r1.h": "例: WIDE1-1", "z.h": "例: WIDE2-2", "z.2": "デジピーターの役割: 広域", "z.3": "残りホップ数: 2", "q.4": "オブジェクト", "q.1": "ステータス", "q.2": "位置", "q.3": "メッセージ", "t2.h": "PATHの設定は2通り", "t2.1": "汎用エイリアス", "t2.2": "特定のデジピーター名", "sg.h": "汎用の中継: WIDEn-N", "sg.2": "周辺のデジピーターを知らなくてよい", "ss.h": "特定のデジピーター: 経路を手で指定", "ss.2": "周辺のデジピーターを知っている必要あり", "tr.h": "PATHは足跡を残す", "tr.1": "PATHはパケットが進むたびに書き換えられ、", "tr.2": "足跡が残る", "st.1": "例: Q2DIG-2", "st.2": "例: Q2DIG-2,Q5DIG-3", "n.names": "PATHに{0}を指定", "n.names2": "PATHに{0}、次に{1}を指定", "mx.h": "例: Q2DIG-2,WIDE2-2", "mx.s": "特定のデジピーターと汎用エイリアス", "mx.2": "同じPATHに両方入れられる", "mi.h": "例: WIDE1-1,WIDE2-1", "n.mix": "まず{0}、次に{1}", "ww.h": "誰が何を中継するか", "sk.h": "例: WIDE2-1", "n.skip": "{0}: フィルインデジピーターは中継しない", "n.repeated": "{0}が中継", "sr.h": "送信と受信", "sr.1": "送信", "sr.2": "受信", "u2.h": "残された足跡", "u2.1": "足跡: 中継した局", "u2.2": "いま送信中の局", "r2.h": "例: WIDE2-2", "k.digi": "デジピーター", "k.other": "他の局", "k.left": "残りホップ数", "n.once": "{0}: どのフィルインデジピーターでも中継可", "n.swap": "{0}がデジピーターのコールサインに置き換わる", "n.twice": "{0}: どの広域デジピーターでも中継可", "n.first": "最初のデジピーターが{0}を挿入、残りホップ数1", "n.second": "2番目のデジピーターがWIDE2-1を{0}に置き換え、残りホップ数0"};
STR["nl"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Deel 2 van een serie", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Hoe het PATH een pakket van digipeater naar digipeater brengt.", "mc.lang": "Taal", "mc.p1": "Deel 1: De basis", "mc.p2": "Deel 2: Het PATH", "prev": "Vorige dia", "next": "Volgende dia", "t.h": "Masterclass APRS", "t.sub": "Het PATH", "u.2": "In detail", "v.h": "Direct of herhaald", "v.1": "Direct", "v.2": "Herhaald", "v.3": "Meerdere keren herhaald", "pk.h": "APRS-pakket", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Weer", "en.h": "Het PATH", "en.2": "Einde van deel 2", "p.who": "Door wie verstuurd", "p.what": "Waarmee verstuurd", "p.how": "Langs welke weg", "p.says": "Information field", "p.kind": "Wat voor gegevens", "w.h": "Voorbeeld: WIDE1-1", "g.h": "WIDE1 en WIDE2", "g.1": "Fill-in-digipeater", "g.1b": "Lokaal, klein bereik", "g.2": "Wide-area-digipeater", "g.2b": "Goede plek, groot bereik", "w.any": "Algemene alias", "w.once": "Soort digipeater: fill-in", "w.left": "Resterende hops: 1", "r1.h": "Voorbeeld: WIDE1-1", "z.h": "Voorbeeld: WIDE2-2", "z.2": "Soort digipeater: wide-area", "z.3": "Resterende hops: 2", "q.4": "Object", "q.1": "Status", "q.2": "Positie", "q.3": "Bericht", "t2.h": "Twee manieren om het PATH in te stellen", "t2.1": "Algemene alias", "t2.2": "Roepnamen van digipeaters", "sg.h": "Algemene aliassen: WIDEn-N", "sg.2": "Je hoeft het netwerk niet te kennen", "ss.h": "Specifieke digipeaters: route zelf bepalen", "ss.2": "Je moet het netwerk kennen", "tr.h": "Het PATH laat een spoor na", "tr.1": "Het PATH wordt onderweg herschreven", "tr.2": "en laat zo een spoor achter", "st.1": "Voorbeeld: Q2DIG-2", "st.2": "Voorbeeld: Q2DIG-2,Q5DIG-3", "n.names": "{0} staat in het PATH", "n.names2": "{0} en daarna {1} staan in het PATH", "mx.h": "Voorbeeld: Q2DIG-2,WIDE2-2", "mx.s": "Specifieke digipeater en algemene alias", "mx.2": "Beide kunnen in hetzelfde PATH staan", "mi.h": "Voorbeeld: WIDE1-1,WIDE2-1", "n.mix": "eerst {0}, daarna {1}", "ww.h": "Wie herhaalt wat", "sk.h": "Voorbeeld: WIDE2-1", "n.skip": "{0}: een fill-in-digipeater herhaalt het niet", "n.repeated": "{0} herhaalde het", "sr.h": "Verzonden en ontvangen", "sr.1": "VERZONDEN", "sr.2": "ONTVANGEN", "u2.h": "Een spoor achterlaten", "u2.1": "Het spoor: wie het herhaalde", "u2.2": "Wie er nu zendt", "r2.h": "Voorbeeld: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "ANDER STATION", "k.left": "RESTERENDE HOPS", "n.once": "{0}: elke fill-in-digipeater mag het herhalen", "n.swap": "de digipeater vervangt {0} door zijn roepnaam", "n.twice": "{0}: elke wide-area-digipeater mag het herhalen", "n.first": "de eerste digipeater voegt {0} in, nog 1 hop over", "n.second": "de tweede digipeater vervangt WIDE2-1 door {0}, geen hops meer over"};
STR["pt-BR"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Parte 2 de uma série", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Como o PATH leva um pacote de digipeater em digipeater.", "mc.lang": "Idioma", "mc.p1": "Parte 1: O básico", "mc.p2": "Parte 2: O PATH", "prev": "Slide anterior", "next": "Próximo slide", "t.h": "Masterclass APRS", "t.sub": "O PATH", "u.2": "Em detalhes", "v.h": "Direto ou repetido", "v.1": "Direto", "v.2": "Repetido", "v.3": "Repetido várias vezes", "pk.h": "Pacote APRS", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "q.6": "Tempo", "en.h": "O PATH", "en.2": "Fim da segunda parte", "p.who": "Quem enviou", "p.what": "O que enviou", "p.how": "Como viaja", "p.says": "Information field", "p.kind": "Que tipo de dado", "w.h": "Exemplo: WIDE1-1", "g.h": "WIDE1 e WIDE2", "g.1": "Digipeater fill-in", "g.1b": "Local, curto alcance", "g.2": "Digipeater regional", "g.2b": "Ponto alto, grande cobertura", "w.any": "Alias genérico", "w.once": "Tipo de digipeater: fill-in", "w.left": "Saltos restantes: 1", "r1.h": "Exemplo: WIDE1-1", "z.h": "Exemplo: WIDE2-2", "z.2": "Tipo de digipeater: regional", "z.3": "Saltos restantes: 2", "q.4": "Objeto", "q.1": "Status", "q.2": "Posição", "q.3": "Mensagem", "t2.h": "Duas formas de definir o PATH", "t2.1": "Alias genérico", "t2.2": "Digipeaters pelo indicativo", "sg.h": "Alias genérico: WIDEn-N", "sg.2": "Não é preciso conhecer a rede", "ss.h": "Digipeaters pelo indicativo: rota manual", "ss.2": "É preciso conhecer a rede", "tr.h": "O PATH deixa um rastro", "tr.1": "O PATH é reescrito enquanto o pacote viaja", "tr.2": "deixando um rastro", "st.1": "Exemplo: Q2DIG-2", "st.2": "Exemplo: Q2DIG-2,Q5DIG-3", "n.names": "o PATH contém {0}", "n.names2": "o PATH contém {0} e depois {1}", "mx.h": "Exemplo: Q2DIG-2,WIDE2-2", "mx.s": "Digipeater pelo indicativo e alias genérico", "mx.2": "Os dois podem estar no mesmo PATH", "mi.h": "Exemplo: WIDE1-1,WIDE2-1", "n.mix": "{0} primeiro, depois {1}", "ww.h": "Quem repete o quê", "sk.h": "Exemplo: WIDE2-1", "n.skip": "{0}: um digipeater fill-in não o repete", "n.repeated": "{0} repetiu", "sr.h": "Enviado e recebido", "sr.1": "ENVIADO", "sr.2": "RECEBIDO", "u2.h": "Deixando um rastro", "u2.1": "O rastro: quem repetiu", "u2.2": "Quem está transmitindo agora", "r2.h": "Exemplo: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "OUTRA ESTAÇÃO", "k.left": "SALTOS RESTANTES", "n.once": "{0}: qualquer digipeater fill-in pode repeti-lo", "n.swap": "o indicativo do digipeater substitui {0}", "n.twice": "{0}: qualquer digipeater regional pode repeti-lo", "n.first": "o primeiro digipeater acrescenta {0}, resta 1 salto", "n.second": "o segundo digipeater troca WIDE2-1 por {0}, restam 0 saltos"};
function detectLang(){const have=["en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR"],want=[new URLSearchParams(location.search).get("lang"),...(navigator.languages||[navigator.language])];
 for(const w of want){if(!w)continue;const l=w.toLowerCase();const e=have.find(h=>h.toLowerCase()===l)||have.find(h=>h.toLowerCase().split("-")[0]===l.split("-")[0]);if(e)return e}return"en"}
let LANG=detectLang();
const words=k=>(STR[LANG]||STR.en)[k]??STR.en[k];
const t=(k,...a)=>words(k).replace(/\{(\d)\}/g,(m,i)=>`<tspan class="hot">${a[i]}</tspan>`);
function translate(){document.documentElement.lang=STR[LANG]?LANG:"en";document.title=words("title");
 document.querySelectorAll("[data-t]").forEach(e=>e.textContent=words(e.dataset.t));
 document.querySelectorAll("[data-t-aria]").forEach(e=>e.setAttribute("aria-label",words(e.dataset.tAria)))}
translate();
function setLang(c){if(!STR[c])c="en";LANG=c;translate();open(at)}
const $=id=>document.getElementById(id),ME="Q1ABC-9",DIGI="Q2DIG-2";
const X=[130,430,730],Y=318;
// each part: how long, where the packet is (from, to), what it says, who sends, the line under it
const PARTS=[
 {ms:1300,a:0,b:0,p:`WIDE1-1`,send:0,note:["n.once","WIDE1-1"]},
 {ms:1200,a:0,b:1,p:`WIDE1-1`,send:0,note:["n.once","WIDE1-1"]},
 {ms:1300,a:1,b:1,p:`${DIGI}*`,send:1,note:["n.swap","WIDE1-1"]},
 {ms:1200,a:1,b:2,p:`${DIGI}*`,send:1,note:["n.swap","WIDE1-1"]},
 {ms:2700,a:2,b:2,p:`${DIGI}*`,send:-1,heard:1,note:null}];
// a text that changes fades out, changes and fades back in; the same everywhere
// the packet goes out at once when the loop starts again, then comes back in at the car
function vanish(el){if(calm.matches)return;el.style.transition="none";el.classList.add("soft","out");void el.getBoundingClientRect();el.style.transition="";clearTimeout(el._v);el._v=setTimeout(()=>el.classList.remove("out"),450)}
const calm=matchMedia("(prefers-reduced-motion: reduce)");
function swap(el,change,soft,key){if(soft&&key!==undefined&&el._k===key)return;el._k=key;
 if(!soft||calm.matches){clearTimeout(el._t);el.classList.remove("out");change();return}
 el.classList.add("soft","out");clearTimeout(el._t);el._t=setTimeout(()=>{change();el.classList.remove("out")},350)}
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
let part=-1,began=0;
function enter(i,sf){part=i;began=performance.now();const s=PARTS[i];if(i===0&&sf)vanish($("pk"));
 swap($("pktext"),()=>{$("pktext").textContent=s.p},sf,s.p);swap($("note"),()=>{$("note").innerHTML=s.note?t(...s.note):""},sf,JSON.stringify(s.note));
 $("w0").classList.toggle("on",s.send===0);$("w1").classList.toggle("on",s.send===1);
 $("r0").classList.toggle("on",s.send===0);$("r1").classList.toggle("on",s.send===1||!!s.heard);
 $("ok").classList.toggle("on",!!s.heard)}
function frame(now){const s=PARTS[part],t=Math.min(1,(now-began)/s.ms),x=X[s.a]+(X[s.b]-X[s.a])*ease(t);
 // the box stays inside the picture at both ends
 $("pk").setAttribute("transform",`translate(${Math.max(120,Math.min(740,x))} ${Y})`);
 if(t>=1)enter((part+1)%PARTS.length,true);
 requestAnimationFrame(frame)}
enter(0);requestAnimationFrame(frame);
// slide 4: two digipeaters, the count going down
const D1="Q2DIG-2",D2="Q5DIG-3",X4=[100,320,540,760],S4=$("s4");
const PARTS4=[
 {ms:1300,a:0,b:0,p:`WIDE2-2`,send:0,n:2,note:["n.twice","WIDE2-2"]},
 {ms:1200,a:0,b:1,p:`WIDE2-2`,send:0,n:2,note:["n.twice","WIDE2-2"]},
 {ms:1300,a:1,b:1,p:`${D1}*,WIDE2-1`,send:1,n:1,note:["n.first",D1+"*"]},
 {ms:1200,a:1,b:2,p:`${D1}*,WIDE2-1`,send:1,n:1,note:["n.first",D1+"*"]},
 {ms:1300,a:2,b:2,p:`${D1},${D2}*`,send:2,n:0,note:["n.second",D2+"*"]},
 {ms:1200,a:2,b:3,p:`${D1},${D2}*`,send:2,n:0,note:["n.second",D2+"*"]},
 {ms:2700,a:3,b:3,p:`${D1},${D2}*`,send:-1,n:0,heard:1,note:null}];
let part4=0,began4=0,w4=220;
function enter4(i,sf){part4=i;began4=performance.now();const s=PARTS4[i];if(i===0&&sf)vanish($("pk4"));
 swap($("note4"),()=>{$("note4").innerHTML=t(...s.note)},sf,JSON.stringify(s.note));
 swap($("pktext4"),()=>{$("pktext4").textContent=s.p;w4=($("pktext4").getComputedTextLength()||220)+32;
  $("pkbox4").setAttribute("x",-w4/2);$("pkbox4").setAttribute("width",w4)},sf,s.p);
 swap($("cnt"),()=>{$("cnt").textContent=s.n;$("cnt").style.fill=s.n?"":"var(--muted)"},sf,s.n);
 [["a",0],["b",1],["c",2]].forEach(([k,j])=>{$("w4"+k).classList.toggle("on",s.send===j);$("r4"+k).classList.toggle("on",s.send===j)});
 $("r4c").classList.toggle("on",s.send===2||!!s.heard);
 $("ok4").classList.toggle("on",!!s.heard)}
function frame4(now){if(!S4.hidden){const s=PARTS4[part4],t=Math.min(1,(now-began4)/s.ms),x=X4[s.a]+(X4[s.b]-X4[s.a])*ease(t);
 $("pk4").setAttribute("transform",`translate(${Math.max(w4/2+10,Math.min(850-w4/2,x))} ${Y})`);
 if(t>=1)enter4((part4+1)%PARTS4.length,true)}
 requestAnimationFrame(frame4)}
requestAnimationFrame(frame4);
// slide 2: the pictures take turns, each with its bullet
function cycle(i){const sl=slides[at];sl.querySelectorAll(".bul,.pic").forEach(e=>e.classList.toggle("on",Number(e.dataset.i)===i));
 const n=sl.querySelectorAll(".pic").length;ticks.push(setTimeout(()=>cycle((i+1)%n),2250))}
// the packet page keeps lighting its rows one after another
function spin(i){const sl=slides[at],big=sl.querySelector(".big"),cur=PK[i%PK.length];
 big.classList.add("focus");big.querySelectorAll(".part").forEach(x=>x.classList.toggle("hot",x.id===cur[0]));
 swap($("cap"),()=>{$("cap").textContent=words(cur[1])},true);ticks.push(setTimeout(()=>spin(i+1),1250))}
const PK=[["qa","p.who"],["qb","p.what"],["qc","p.how"],["qe","p.kind"],["qd","p.says"]];
// page 7: arrows pointing at the separators
function drawSeps(){const g=$("seps");g.textContent="";
 slides[at].querySelectorAll(".big .part.dim").forEach(t=>{const e=t.getExtentOfChar(0),x=e.x+e.width/2;
  const a=document.createElementNS("http://www.w3.org/2000/svg","path");a.setAttribute("class","arrow");
  a.setAttribute("d",`M${x} 52V98M${x-7} 89L${x} 98L${x+7} 89`);g.appendChild(a)})}
// two more travelling pages: a set path through one digipeater and through two
function travelPage(cfg){const sl=document.querySelector(cfg.sel).closest("section"),$$=i=>sl.querySelector("#"+i+cfg.suf);const T={part:0,began:0,w:150};
 function enter(i,sf){T.part=i;T.began=performance.now();const s=cfg.parts[i];if(i===0&&sf)vanish($$("pk"));
  swap($$("pktext"),()=>{$$("pktext").textContent=s.p;T.w=($$("pktext").getComputedTextLength()||120)+32;$$("pkbox").setAttribute("x",-T.w/2);$$("pkbox").setAttribute("width",T.w)},sf,s.p);
  swap($$("note"),()=>{$$("note").innerHTML=s.note?t(...s.note):""},sf,JSON.stringify(s.note));
  cfg.waves.forEach((w,j)=>$$(w).classList.toggle("on",s.send===j));
  cfg.reach.forEach((r,j)=>$$(r).classList.toggle("on",s.send===j||(!!s.heard&&j===cfg.reach.length-1)));
  if(cfg.skip)$$(cfg.skip).classList.toggle("on",!!s.skip);
  $$("ok").classList.toggle("on",!!s.heard)}
 function frame(now){if(!sl.hidden){const s=cfg.parts[T.part],u=Math.min(1,(now-T.began)/s.ms),x=cfg.X[s.a]+(cfg.X[s.b]-cfg.X[s.a])*ease(u);
  $$("pk").setAttribute("transform",`translate(${Math.max(T.w/2+10,Math.min(850-T.w/2,x))} ${Y})`);if(u>=1)enter((T.part+1)%cfg.parts.length,true)}
  requestAnimationFrame(frame)}
 requestAnimationFrame(frame);sl.__enter=enter;sl.__ms=cfg.parts.reduce((a,x)=>a+x.ms,0)}
travelPage({sel:"#ttlb",suf:"_b",X:[130,430,730],waves:["w0","w1"],reach:["r0","r1"],parts:[
 {ms:1300,a:0,b:0,p:"Q2DIG-2",send:0,note:["n.names","Q2DIG-2"]},{ms:1200,a:0,b:1,p:"Q2DIG-2",send:0,note:["n.names","Q2DIG-2"]},
 {ms:1300,a:1,b:1,p:"Q2DIG-2*",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:1200,a:1,b:2,p:"Q2DIG-2*",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:2700,a:2,b:2,p:"Q2DIG-2*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttlc",suf:"_c",X:[100,320,540,760],waves:["w4a","w4b","w4c"],reach:["r4a","r4b","r4c"],parts:[
 {ms:1300,a:0,b:0,p:"Q2DIG-2,Q5DIG-3",send:0,note:["n.names2","Q2DIG-2","Q5DIG-3"]},{ms:1200,a:0,b:1,p:"Q2DIG-2,Q5DIG-3",send:0,note:["n.names2","Q2DIG-2","Q5DIG-3"]},
 {ms:1300,a:1,b:1,p:"Q2DIG-2*,Q5DIG-3",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:1200,a:1,b:2,p:"Q2DIG-2*,Q5DIG-3",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:1300,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.repeated","Q5DIG-3*"]},{ms:1200,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.repeated","Q5DIG-3*"]},
 {ms:2700,a:3,b:3,p:"Q2DIG-2,Q5DIG-3*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttld2",suf:"_d",X:[70,270,450,625,790],waves:["w0","w1","w2","w3"],reach:["r0","r1","r2","r3"],parts:[
 {ms:1300,a:0,b:0,p:"Q2DIG-2,WIDE2-2",send:0,note:["n.names2","Q2DIG-2","WIDE2-2"]},{ms:1200,a:0,b:1,p:"Q2DIG-2,WIDE2-2",send:0,note:["n.names2","Q2DIG-2","WIDE2-2"]},
 {ms:1300,a:1,b:1,p:"Q2DIG-2*,WIDE2-2",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:1200,a:1,b:2,p:"Q2DIG-2*,WIDE2-2",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:1300,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*,WIDE2-1",send:2,note:["n.repeated","Q5DIG-3*"]},{ms:1200,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*,WIDE2-1",send:2,note:["n.repeated","Q5DIG-3*"]},
 {ms:1300,a:3,b:3,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:3,note:["n.repeated","Q6DIG-4*"]},{ms:1200,a:3,b:4,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:3,note:["n.repeated","Q6DIG-4*"]},
 {ms:2700,a:4,b:4,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:-1,heard:1,note:null}]});
// the data type identifier page: one after the other
const KINDS=[[">","q.1"],["=","q.2"],[":","q.3"],[";","q.4"],["_","q.6"]];let kindTimer;
function payload(i){const big=$("plbig"),cap=$("plcap");clearTimeout(kindTimer);if(!big||slides[at].querySelector("#plbig")!==big)return;
 if(i===0)big._k=cap._k=undefined;const [c,k]=KINDS[i%KINDS.length];
 swap(big,()=>{big.textContent=c},true,c);swap(cap,()=>{cap.textContent=words(k)},true,k);
 kindTimer=setTimeout(()=>payload(i+1),1200)}
travelPage({sel:"#ttle",suf:"_e",X:[100,320,540,760],waves:["w0","w1","w2"],reach:["r0","r1","r2"],parts:[
 {ms:1300,a:0,b:0,p:"WIDE1-1,WIDE2-1",send:0,note:["n.mix","WIDE1-1","WIDE2-1"]},{ms:1200,a:0,b:1,p:"WIDE1-1,WIDE2-1",send:0,note:["n.mix","WIDE1-1","WIDE2-1"]},
 {ms:1300,a:1,b:1,p:"Q2DIG-2*,WIDE2-1",send:1,note:["n.swap","WIDE1-1"]},{ms:1200,a:1,b:2,p:"Q2DIG-2*,WIDE2-1",send:1,note:["n.swap","WIDE1-1"]},
 {ms:1300,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.swap","WIDE2-1"]},{ms:1200,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.swap","WIDE2-1"]},
 {ms:2700,a:3,b:3,p:"Q2DIG-2,Q5DIG-3*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttls",suf:"_s",X:[100,320,540,760],waves:["w0","w1"],reach:["r0","r1"],skip:"no",parts:[
 {ms:1300,a:0,b:0,p:"WIDE2-1",send:0,note:["n.skip","WIDE2-1"]},{ms:1700,a:0,b:2,p:"WIDE2-1",send:0,skip:1,note:["n.skip","WIDE2-1"]},
 {ms:1300,a:2,b:2,p:"Q5DIG-3*",send:1,note:["n.swap","WIDE2-1"]},{ms:1200,a:2,b:3,p:"Q5DIG-3*",send:1,note:["n.swap","WIDE2-1"]},
 {ms:2700,a:3,b:3,p:"Q5DIG-3*",send:-1,heard:1,note:null}]});
// a text that is too wide for its page (a long translation) gets a smaller size, never more than it needs
function fitText(sl){const sv=sl.querySelector('svg[viewBox="0 0 860 400"]');if(!sv)return;const R=sv.getBoundingClientRect();if(!R.width)return;const u=R.width/860;
 sv.querySelectorAll("text").forEach(t=>{if(t.closest("#pk,#pk3,[id^=pk_],#pk4,.fblk,.blk"))return;
  if(t._fs===undefined)t._fs=t.style.fontSize;else t.style.fontSize=t._fs;
  const b=t.getBoundingClientRect();if(!b.width)return;const l=(b.left-R.left)/u,r=(b.right-R.left)/u;if(l>=4&&r<=856)return;
  const x=Number(t.getAttribute("x")||0),a=t.getAttribute("text-anchor"),avail=a==="middle"?2*Math.min(x-4,856-x):a==="end"?x-4:856-l,w=r-l;
  if(avail<=0||w<=avail)return;t.style.fontSize=(parseFloat(getComputedStyle(t).fontSize)*avail/w*.98)+"px"})}
// the real packet: a line from each part of it to its box
function drawLinks(sl){const g=sl.querySelector("#lk19");if(!g)return;g.textContent="";const t=sl.querySelector("#pk19"),ns="http://www.w3.org/2000/svg",cx=[106,268,430,592,754];let i=0;
 [...t.querySelectorAll("tspan")].forEach(sp=>{const n=sp.textContent.length,m=/\bp([1-5])\b/.exec(sp.getAttribute("class")||"");
  if(m&&n){const a=t.getStartPositionOfChar(i),b=t.getEndPositionOfChar(i+n-1),x=(a.x+b.x)/2,bx=cx[m[1]-1],p=document.createElementNS(ns,"path");
   p.setAttribute("class","l"+m[1]);p.setAttribute("d",`M${x} 126C${x} 190 ${bx} 186 ${bx} 246`);g.appendChild(p)}i+=n})}
// the slides
const slides=[...document.querySelectorAll("[data-slide]")];let at=0,ticks=[];
// Next waits until a page's animation has run once; a page already seen lets go at once
const sum=l=>l.reduce((a,x)=>a+x.ms,0),seen=new Set();
function playMs(sl){const at=[...sl.querySelectorAll(".step")].map(x=>Number(x.dataset.at)),big=sl.querySelector(".big");
 return Math.max(at.length?450+750*Math.max(...at):0,sl.querySelector("#pk")?sum(PARTS):0,sl===S4?sum(PARTS4):0,sl.__ms||0,
  sl.querySelector(".pic")?2250*sl.querySelectorAll(".pic").length:0,big&&big.dataset.loop!==undefined?350+1250*PK.length:0,sl.querySelector("#plbig")?150+1200*KINDS.length:0)}
function waitNext(){const last=at===slides.length-1,sl=slides[at],b=$("next");b.disabled=last||!seen.has(sl);
 if(!last&&b.disabled)ticks.push(setTimeout(()=>{seen.add(sl);b.disabled=false},playMs(sl)));else seen.add(sl)}
function open(n){const prev=at;const flipFrom=slides[at].querySelector("#recv")?.getBoundingClientRect(),was={};slides[at].querySelectorAll("[data-blk]").forEach(e=>was[e.dataset.blk]=e.getBoundingClientRect());at=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.hidden=i!==at);
 $("no").textContent=`${at+1} / ${slides.length}`;$("prev").disabled=at===0;
 ticks.forEach(clearTimeout);ticks=[];waitNext();
 const steps=[...slides[at].querySelectorAll(".step")];steps.forEach(s=>s.classList.remove("on","fade"));
 const big=slides[at].querySelector(".big");if(big){big.classList.remove("focus");big.querySelectorAll(".part").forEach(p=>p.classList.remove("hot"))}
 steps.forEach(s=>ticks.push(setTimeout(()=>{s.classList.add("on");if(s.dataset.mk){const m=slides[at].querySelector(".mini");m.querySelectorAll("tspan[data-k]").forEach(x=>x.classList.toggle("on",x.dataset.k===s.dataset.mk))}
  if(s.dataset.hl){big.classList.add("focus");big.querySelectorAll(".part").forEach(p=>p.classList.toggle("hot",p.id===s.dataset.hl||(!!p.id&&p.id===s.dataset.hl2)))}},150+750*Number(s.dataset.at))));
 if(big){const end=150+750*(Math.max(...steps.map(x=>Number(x.dataset.at)))+3);
  ticks.push(setTimeout(()=>big.dataset.loop!==undefined?0:big.classList.remove("focus"),end));if(big.dataset.loop!==undefined)ticks.push(setTimeout(()=>spin(0),350))}
 if(slides[at].querySelector("#pk"))enter(0);
 if(slides[at]===S4)enter4(0);
 if(slides[at].__enter)slides[at].__enter(0);
 if(slides[at].querySelector(".pic"))cycle(0);
 if(slides[at].querySelector("#seps"))drawSeps();
 const mini=slides[at].querySelector(".mini");
 if(mini&&mini.dataset.from&&flipFrom&&flipFrom.width&&prev!==at){const sv=mini.ownerSVGElement.getBoundingClientRect(),u=sv.width/860,d=mini.getBoundingClientRect();
  mini.style.transition="none";mini.style.transform="none";const d0=mini.getBoundingClientRect();const k=flipFrom.width/d0.width;
  const cx=v=>(v.left+v.width/2-sv.left)/u,cy=v=>(v.top+v.height/2-sv.top)/u,O=[840,28];
  mini.style.transform=`translate(${cx(flipFrom)-O[0]-k*(cx(d0)-O[0])}px,${cy(flipFrom)-O[1]-k*(cy(d0)-O[1])}px) scale(${k})`;
  void mini.getBoundingClientRect();mini.style.transition="";mini.style.transform=""}
 if(prev!==at)slides[at].querySelectorAll(".fblk[data-blk]").forEach(fb=>{const r=was[fb.dataset.blk];fb.style.transition="none";fb.style.transform="";if(!r||!r.width)return;
  const u=fb.ownerSVGElement.getBoundingClientRect().width/860,d0=fb.getBoundingClientRect(),dx=(r.left-d0.left)/u,dy=(r.top-d0.top)/u;if(Math.abs(dx)<1&&Math.abs(dy)<1)return;
  fb.style.transform=`translate(${dx}px,${dy}px)`;void fb.getBoundingClientRect();fb.style.transition="transform .9s ease";fb.style.transform=""});
 if(mini){mini.querySelectorAll("tspan[data-k]").forEach(x=>x.classList.toggle("on",x.dataset.k===mini.dataset.hl));}
 if(slides[at].querySelector("#plbig")){["plbig","plcap"].forEach(id=>$(id).classList.add("soft","out"));ticks.push(setTimeout(()=>payload(0),150))}
 if($("cap")&&slides[at].contains($("cap")))$("cap").classList.add("soft","out");fitText(slides[at]);drawLinks(slides[at])}
// the list of boxes: a click opens that box's deep dive; every deep-dive page has a way back
const HUB=slides.findIndex(x=>x.hasAttribute("data-hub"));
function dive(g){const i=slides.findIndex(x=>x.dataset.sec===g.dataset.go);if(i>=0)open(i)}
addEventListener("click",e=>{const g=e.target.closest("[data-go]");if(g)dive(g)});
addEventListener("keydown",e=>{const g=e.target.closest&&e.target.closest("[data-go]");if(g&&(e.key==="Enter"||e.key===" ")){e.preventDefault();dive(g)}});
slides.forEach((x,i)=>{if(HUB<0||i<=HUB)return;const slot=x.querySelector(".brand>span:last-child");if(!slot)return;
 const b=document.createElement("button");b.className="back";b.setAttribute("aria-label",words("pk.h"));
 [1,2,3,4,5].forEach(n=>{const q=document.createElement("span");q.className="sq";q.style.background=`var(--c${n})`;b.appendChild(q)});b.onclick=()=>open(HUB);slot.prepend(b)});
$("prev").onclick=()=>open(at-1);$("next").onclick=()=>open(at+1);
addEventListener("keydown",e=>{if(e.key==="ArrowRight"&&!$("next").disabled)open(at+1);if(e.key==="ArrowLeft")open(at-1)});
open(Number(location.hash.slice(1)||1)-1);

document.querySelectorAll(".langs [data-lang]").forEach(b=>{b.onclick=()=>{setLang(b.dataset.lang);mark();history.replaceState(null,"",location.pathname+"?lang="+b.dataset.lang)}});
function mark(){document.querySelectorAll(".langs [data-lang]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.lang===LANG)));
 document.querySelectorAll(".parts a").forEach(a=>a.setAttribute("href",a.dataset.to+"?lang="+LANG))}
mark();
