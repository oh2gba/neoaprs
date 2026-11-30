document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});

// all words the viewer reads live here, one block per language; calls, paths and packets are data and stay in the slides
const STR={en:{
 "title": "NeoAPRS Masterclass",
 "brand": "Masterclass",
 "mc.flag": "Part 1 of a series",
 "mc.h": "NeoAPRS Masterclass",
 "mc.lead": "How an APRS packet is built, and how it finds its way. More parts follow.",
 "mc.lang": "Language",
 "prev": "Previous slide",
 "next": "Next slide",
 "t.h": "Masterclass APRS",
 "t.sub": "The basics",
 "w2.h": "Two ways to use APRS",
 "w2.1": "Radio with APRS built in",
 "w2.2": "Computer connected to radio",
 "b.h": "APRS in brief",
 "b.h2": "What can be sent",
 "b.1": "Position",
 "b.2": "Messages",
 "b.3": "Weather",
 "s.h": "What a packet sounds like",
 "s.1": "A short burst, under a second",
 "s.2": "Two tones: 1200 and 2200 Hz",
 "s.play": "Play the sound",
 "b.4": "Status, bulletins and more",
 "a.1": "Short packets",
 "a.2": "sent digitally",
 "a.3": "over amateur radio",
 "a.4": "Many radios are APRS ready",
 "u.h": "Understanding APRS",
 "u.2": "A deep dive",
 "u.3": "What is in an APRS packet",
 "v.h": "Direct or repeated",
 "v.1": "Directly",
 "v.2": "Repeated",
 "v.3": "Repeated several times",
 "p.h": "APRS packet",
 "pk.h": "APRS packet",
 "bd.src": "Who sent it",
 "bd.dst": "What sent it",
 "bd.via": "How it travels",
 "bd.typ": "What kind of data",
 "bd.inf": "The data",

 "bk.src.1": "Source",
 "bk.src.2": "address",
 "bk.dst.1": "Destination",
 "bk.dst.2": "address",
 "bk.via.1": "Digipeater",
 "bk.via.2": "via PATH",
 "bk.typ.1": "Data type",
 "bk.typ.2": "identifier",
 "bk.inf.1": "Information",
 "bk.inf.2": "field",
 "dv.src.1": "Callsign",
 "dv.src.2": "Substation identifier (SSID)",
 "dv.dst.1": "Radio type",
 "dv.dst.2": "Computer program",
 "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D",
 "dv.dst.2x": "NeoAPRS",
 "dv.via.0": "Sent directly, not repeated",
 "dv.via.1": "Any digipeater may repeat it",
 "dv.via.2": "Only the digipeaters you choose",
 "dv.typ.1": "Position",
 "dv.typ.2": "Status",
 "dv.typ.3": "Message",
 "dv.typ.4": "Object",
 "dv.typ.5": "Weather",
 "dv.inf.1": "Text message",
 "dv.inf.2": "Weather report",
 "dv.inf.3": "Position",
 "sd.1": "Callsign",
 "sd.2": "Substation identifier (SSID)",
 "sd.h": "Source address",
 "dd.1": "Usually the first two letters",
 "dd.2": "Device identifier",
 "dd.h": "Destination address",
 "td.h": "Data type identifier",
 "q.6": "Weather",
 "im.1": "Data type: message",
 "im.2": "Addressee",
 "im.3": "Message text",
 "im.h": "Example: a message",
 "is.1": "Data type: status",
 "is.2": "Status text",
 "is.h": "Example: a status",
 "ip.1": "Data type: position",
 "ip.2": "Latitude",
 "ip.3": "Longitude",
 "ip.4": "Symbol: car",
 "ip.h": "Example: a position",
 "sx.h": "One callsign, several stations",
 "sx.0": "Primary station",
 "sx.7": "Handheld (HT)",
 "sx.9": "Primary mobile",
 "sx.10": "Internet, IGate",
 "sx.13": "Weather station",
 "dx.h": "One code per radio or program",
 "dx.1": "Kenwood radios",
 "dx.2": "Yaesu radios",
 "dx.3": "Icom radios",
 "dx.4": "WinAPRS",
 "dw.h": "Why it matters",
 "dw.1": "Shows which radio or program sent it",
 "dw.2": "The version helps when troubleshooting",
 "dw.3": "Some radios put part of the position here",
 "en.h": "The basics of APRS",
 "en.2": "End of part one",
 "fq.h": "Where it happens",
 "fq.1": "Europe",
 "fq.2": "North America",
 "fq.4": "Various frequencies",
 "fq.3": "Other regions may use other frequencies",
 "p.who": "Who sent it",
 "p.what": "What sent it",
 "p.how": "How it travels",
 "p.says": "Information field",
 "p.msg": "On my way",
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
 "m.h": "Who sent it",
 "d.h": "What sent it",
 "h.h": "How it travels",
 "kd.h": "What kind of data",
 "q.4": "Object",
 "q.h": "Information field",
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
STR["de"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Teil 1 einer Reihe", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Wie ein APRS-Paket aufgebaut ist und wie es seinen Weg findet. Weitere Teile folgen.", "mc.lang": "Sprache", "prev": "Vorherige Folie", "next": "Nächste Folie", "t.h": "Masterclass APRS", "t.sub": "Die Grundlagen", "w2.h": "Zwei Wege, APRS zu nutzen", "w2.1": "Funkgerät mit eingebautem APRS", "w2.2": "Computer am Funkgerät", "b.h": "APRS in Kürze", "b.h2": "Was gesendet werden kann", "b.1": "Position", "b.2": "Nachrichten", "b.3": "Wetter", "s.h": "Wie ein Paket klingt", "s.1": "Ein kurzes Schnarren, keine Sekunde lang", "s.2": "Zwei Töne: 1200 und 2200 Hz", "s.play": "Ton abspielen", "b.4": "Status, Bulletins und mehr", "a.1": "Kurze Pakete", "a.2": "digital gesendet", "a.3": "per Amateurfunk", "a.4": "Viele Funkgeräte sind APRS-fähig", "u.h": "APRS verstehen", "u.2": "Im Detail", "u.3": "Was in einem APRS-Paket steckt", "v.h": "Direkt oder wiederholt", "v.1": "Direkt", "v.2": "Wiederholt", "v.3": "Mehrfach wiederholt", "p.h": "APRS-Paket", "pk.h": "APRS-Paket", "bd.src": "Wer gesendet hat", "bd.dst": "Womit gesendet wurde", "bd.via": "Welchen Weg es nimmt", "bd.typ": "Was für Daten", "bd.inf": "Die Daten", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Rufzeichen", "dv.src.2": "Kennziffer (SSID)", "dv.dst.1": "Funkgerätetyp", "dv.dst.2": "Computerprogramm", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Direkt gesendet, nicht wiederholt", "dv.via.1": "Jeder Digipeater darf es wiederholen", "dv.via.2": "Nur die gewählten Digipeater", "dv.typ.1": "Position", "dv.typ.2": "Status", "dv.typ.3": "Nachricht", "dv.typ.4": "Objekt", "dv.typ.5": "Wetter", "dv.inf.1": "Textnachricht", "dv.inf.2": "Wetterbericht", "dv.inf.3": "Position", "sd.1": "Rufzeichen", "sd.2": "Kennziffer (SSID)", "sd.h": "Source address", "dd.1": "Meist die ersten zwei Buchstaben", "dd.2": "Gerätekennung", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Wetter", "im.1": "Datentyp: Nachricht", "im.2": "Empfänger", "im.3": "Nachrichtentext", "im.h": "Beispiel: eine Nachricht", "is.1": "Datentyp: Status", "is.2": "Statustext", "is.h": "Beispiel: ein Status", "ip.1": "Datentyp: Position", "ip.2": "Breitengrad", "ip.3": "Längengrad", "ip.4": "Symbol: Auto", "ip.h": "Beispiel: eine Position", "sx.h": "Ein Rufzeichen, mehrere Stationen", "sx.0": "Hauptstation", "sx.7": "Handfunkgerät", "sx.9": "Mobilstation", "sx.10": "Internet, IGate", "sx.13": "Wetterstation", "dx.h": "Eine Kennung je Funkgerät oder Programm", "dx.1": "Kenwood-Funkgeräte", "dx.2": "Yaesu-Funkgeräte", "dx.3": "Icom-Funkgeräte", "dx.4": "WinAPRS", "dw.h": "Wozu das gut ist", "dw.1": "Zeigt, welches Funkgerät oder Programm gesendet hat", "dw.2": "Die Version hilft bei der Fehlersuche", "dw.3": "Manche Funkgeräte legen einen Teil der Position hier ab", "en.h": "Die Grundlagen von APRS", "en.2": "Ende von Teil eins", "fq.h": "Wo APRS läuft", "fq.1": "Europa", "fq.2": "Nordamerika", "fq.3": "Andere Regionen können andere Frequenzen nutzen", "p.who": "Wer gesendet hat", "p.what": "Womit gesendet wurde", "p.how": "Welchen Weg es nimmt", "p.says": "Information field", "p.msg": "Bin unterwegs", "p.kind": "Was für Daten", "w.h": "Beispiel: WIDE1-1", "g.h": "WIDE1 und WIDE2", "g.1": "Fill-in-Digipeater", "g.1b": "Lokal, kurze Reichweite", "g.2": "Wide-Digipeater", "g.2b": "Guter Standort, große Reichweite", "w.any": "Allgemeiner Alias", "w.once": "Digipeater-Typ: Fill-in", "w.left": "Verbleibende Sprünge: 1", "r1.h": "Beispiel: WIDE1-1", "z.h": "Beispiel: WIDE2-2", "z.2": "Digipeater-Typ: Wide", "z.3": "Verbleibende Sprünge: 2", "m.h": "Wer gesendet hat", "d.h": "Womit gesendet wurde", "h.h": "Welchen Weg es nimmt", "kd.h": "Was für Daten", "q.4": "Objekt", "q.h": "Information field", "q.1": "Status", "q.2": "Position", "q.3": "Nachricht", "t2.h": "Zwei Wege, den PATH festzulegen", "t2.1": "Allgemeiner Alias", "t2.2": "Namen bestimmter Digipeater", "sg.h": "Allgemeines Digipeating: WIDEn-N", "sg.2": "Man muss das Netz nicht kennen", "ss.h": "Bestimmte Digipeater: manuelles Routing", "ss.2": "Man muss das Netz kennen", "tr.h": "Der PATH hinterlässt eine Spur", "tr.1": "Der PATH wird unterwegs umgeschrieben", "tr.2": "und hinterlässt eine Spur", "st.1": "Beispiel: Q2DIG-2", "st.2": "Beispiel: Q2DIG-2,Q5DIG-3", "n.names": "im PATH steht {0}", "n.names2": "im PATH steht {0}, dann {1}", "mx.h": "Beispiel: Q2DIG-2,WIDE2-2", "mx.s": "Bestimmter Digipeater und allgemeiner Alias", "mx.2": "Beides im selben PATH möglich", "mi.h": "Beispiel: WIDE1-1,WIDE2-1", "n.mix": "erst {0}, dann {1}", "n.repeated": "{0} hat es wiederholt", "sr.h": "Gesendet und empfangen", "sr.1": "GESENDET", "sr.2": "EMPFANGEN", "u2.h": "Spuren im PATH", "u2.1": "Die Spur: wer es wiederholt hat", "u2.2": "Wer gerade sendet", "r2.h": "Beispiel: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "ANDERE STATION", "k.left": "VERBLEIBENDE SPRÜNGE", "n.once": "{0}: jeder Fill-in-Digipeater darf es wiederholen", "n.swap": "das Rufzeichen des Digipeaters ersetzt {0}", "n.twice": "{0}: jeder Wide-Digipeater darf es wiederholen", "n.first": "der erste Digipeater fügt {0} ein, noch 1 Sprung", "n.second": "der zweite Digipeater ersetzt WIDE2-1 durch {0}, keine Sprünge mehr", "fq.4": "Verschiedene Frequenzen"};
STR["es"]={"title": "Masterclass de NeoAPRS", "brand": "Masterclass", "mc.flag": "Parte 1 de una serie", "mc.h": "Masterclass de NeoAPRS", "mc.lead": "Cómo se compone un paquete APRS y cómo llega a su destino. Habrá más partes.", "mc.lang": "Idioma", "prev": "Diapositiva anterior", "next": "Diapositiva siguiente", "t.h": "Masterclass APRS", "t.sub": "Lo básico", "w2.h": "Dos formas de usar APRS", "w2.1": "Radio con APRS integrado", "w2.2": "Ordenador conectado a la radio", "b.h": "APRS en pocas palabras", "b.h2": "Qué se puede enviar", "b.1": "Posición", "b.2": "Mensajes", "b.3": "Meteorología", "s.h": "Cómo suena un paquete", "s.1": "Una ráfaga de menos de un segundo", "s.2": "Dos tonos: 1200 y 2200 Hz", "s.play": "Escuchar el sonido", "b.4": "Estado, boletines y más", "a.1": "Paquetes cortos", "a.2": "enviados en modo digital", "a.3": "por las bandas de aficionado", "a.4": "Muchas radios ya traen APRS", "u.h": "Entender APRS", "u.2": "A fondo", "u.3": "Qué hay en un paquete APRS", "v.h": "Directo o repetido", "v.1": "Directo", "v.2": "Repetido", "v.3": "Repetido varias veces", "p.h": "Paquete APRS", "pk.h": "Paquete APRS", "bd.src": "Quién lo envió", "bd.dst": "Con qué se envió", "bd.via": "Por dónde viaja", "bd.typ": "Qué tipo de datos", "bd.inf": "Los datos", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Indicativo", "dv.src.2": "Identificador de estación (SSID)", "dv.dst.1": "Modelo de radio", "dv.dst.2": "Programa de ordenador", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Enviado en directo, sin repetir", "dv.via.1": "Cualquier digipeater puede repetirlo", "dv.via.2": "Solo los digipeaters que elijas", "dv.typ.1": "Posición", "dv.typ.2": "Estado", "dv.typ.3": "Mensaje", "dv.typ.4": "Objeto", "dv.typ.5": "Meteorología", "dv.inf.1": "Texto del mensaje", "dv.inf.2": "Informe meteorológico", "dv.inf.3": "Posición", "sd.1": "Indicativo", "sd.2": "Identificador de estación (SSID)", "sd.h": "Source address", "dd.1": "Normalmente las dos primeras letras", "dd.2": "Identificador del equipo", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Meteorología", "im.1": "Tipo de datos: mensaje", "im.2": "Destinatario", "im.3": "Texto del mensaje", "im.h": "Ejemplo: un mensaje", "is.1": "Tipo de datos: estado", "is.2": "Texto de estado", "is.h": "Ejemplo: un estado", "ip.1": "Tipo de datos: posición", "ip.2": "Latitud", "ip.3": "Longitud", "ip.4": "Símbolo: coche", "ip.h": "Ejemplo: una posición", "sx.h": "Un indicativo, varias estaciones", "sx.0": "Estación principal", "sx.7": "Portátil (HT)", "sx.9": "Móvil principal", "sx.10": "Internet, IGate", "sx.13": "Estación meteorológica", "dx.h": "Un código por radio o programa", "dx.1": "Radios Kenwood", "dx.2": "Radios Yaesu", "dx.3": "Radios Icom", "dx.4": "WinAPRS", "dw.h": "Para qué sirve", "dw.1": "Muestra qué radio o programa lo envió", "dw.2": "La versión ayuda a diagnosticar fallos", "dw.3": "Algunas radios ponen aquí parte de la posición", "en.h": "Lo básico de APRS", "en.2": "Fin de la primera parte", "fq.h": "En qué frecuencias", "fq.1": "Europa", "fq.2": "Norteamérica", "fq.3": "Otras regiones pueden usar otras frecuencias", "p.who": "Quién lo envió", "p.what": "Con qué se envió", "p.how": "Por dónde viaja", "p.says": "Information field", "p.msg": "En camino", "p.kind": "Qué tipo de datos", "w.h": "Ejemplo: WIDE1-1", "g.h": "WIDE1 y WIDE2", "g.1": "Digipeater de relleno", "g.1b": "Local, de corto alcance", "g.2": "Digipeater de amplia cobertura", "g.2b": "Buen emplazamiento, gran alcance", "w.any": "Alias genérico", "w.once": "Tipo de digipeater: relleno", "w.left": "Saltos restantes: 1", "r1.h": "Ejemplo: WIDE1-1", "z.h": "Ejemplo: WIDE2-2", "z.2": "Tipo de digipeater: amplia cobertura", "z.3": "Saltos restantes: 2", "m.h": "Quién lo envió", "d.h": "Con qué se envió", "h.h": "Por dónde viaja", "kd.h": "Qué tipo de datos", "q.4": "Objeto", "q.h": "Information field", "q.1": "Estado", "q.2": "Posición", "q.3": "Mensaje", "t2.h": "Dos formas de definir el PATH", "t2.1": "Alias genérico", "t2.2": "Nombres de digipeaters concretos", "sg.h": "Alias genérico: WIDEn-N", "sg.2": "No hace falta conocer la red", "ss.h": "Digipeaters concretos: ruta manual", "ss.2": "Hace falta conocer la red", "tr.h": "El PATH deja un rastro", "tr.1": "El PATH se reescribe mientras el paquete viaja", "tr.2": "y deja un rastro", "st.1": "Ejemplo: Q2DIG-2", "st.2": "Ejemplo: Q2DIG-2,Q5DIG-3", "n.names": "el PATH incluye {0}", "n.names2": "el PATH incluye {0} y luego {1}", "mx.h": "Ejemplo: Q2DIG-2,WIDE2-2", "mx.s": "Digipeater concreto y alias genérico", "mx.2": "Ambos pueden ir en el mismo PATH", "mi.h": "Ejemplo: WIDE1-1,WIDE2-1", "n.mix": "primero {0}, luego {1}", "n.repeated": "{0} lo repitió", "sr.h": "Enviado y recibido", "sr.1": "ENVIADO", "sr.2": "RECIBIDO", "u2.h": "El rastro que deja", "u2.1": "El rastro: quién lo repitió", "u2.2": "Quién transmite ahora", "r2.h": "Ejemplo: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "OTRA ESTACIÓN", "k.left": "SALTOS RESTANTES", "n.once": "{0}: cualquier digipeater de relleno puede repetirlo", "n.swap": "el digipeater cambia {0} por su indicativo", "n.twice": "{0}: cualquier digipeater de amplia cobertura puede repetirlo", "n.first": "el primer digipeater añade {0}, queda 1 salto", "n.second": "el segundo digipeater cambia WIDE2-1 por {0}, no quedan saltos", "fq.4": "Varias frecuencias"};
STR["fi"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Sarjan 1. osa", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Miten APRS-paketti rakentuu ja miten se löytää perille. Lisää osia on tulossa.", "mc.lang": "Kieli", "prev": "Edellinen dia", "next": "Seuraava dia", "t.h": "Masterclass APRS", "t.sub": "Perusteet", "w2.h": "Kaksi tapaa käyttää APRS:ää", "w2.1": "Radio, jossa on APRS", "w2.2": "Radioon kytketty tietokone", "b.h": "APRS lyhyesti", "b.h2": "Mitä voi lähettää", "b.1": "Sijainti", "b.2": "Viestit", "b.3": "Sää", "s.h": "Miltä paketti kuulostaa", "s.1": "Lyhyt purske, alle sekunnin", "s.2": "Kaksi taajuutta: 1200 ja 2200 Hz", "s.play": "Kuuntele ääni", "b.4": "Tilaviestit, tiedotteet ja paljon muuta", "a.1": "Lyhyitä paketteja", "a.2": "digitaalisesti lähetettyinä", "a.3": "radioamatöörikaistoilla", "a.4": "Moni radio osaa APRS:n", "u.h": "APRS tutuksi", "u.2": "Syvemmälle", "u.3": "Mitä APRS-paketissa on", "v.h": "Suoraan vai toistettuna", "v.1": "Suoraan", "v.2": "Toistettuna", "v.3": "Monta kertaa toistettuna", "p.h": "APRS-paketti", "pk.h": "APRS-paketti", "bd.src": "Kuka lähetti", "bd.dst": "Millä lähetettiin", "bd.via": "Mitä reittiä", "bd.typ": "Millaista tietoa", "bd.inf": "Tieto", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Kutsu", "dv.src.2": "Aseman tunniste (SSID)", "dv.dst.1": "Radiomalli", "dv.dst.2": "Tietokoneohjelma", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Lähetetään suoraan, ei toisteta", "dv.via.1": "Mikä tahansa digipeateri voi toistaa sen", "dv.via.2": "Vain valitsemasi digipeaterit", "dv.typ.1": "Sijainti", "dv.typ.2": "Tilaviesti", "dv.typ.3": "Viesti", "dv.typ.4": "Kohde", "dv.typ.5": "Sää", "dv.inf.1": "Viestin teksti", "dv.inf.2": "Sääraportti", "dv.inf.3": "Sijainti", "sd.1": "Kutsu", "sd.2": "Aseman tunniste (SSID)", "sd.h": "Source address", "dd.1": "Yleensä kaksi ensimmäistä kirjainta", "dd.2": "Laitteen tunniste", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Sää", "im.1": "Tietotyyppi: viesti", "im.2": "Vastaanottaja", "im.3": "Viestin teksti", "im.h": "Esimerkki: viesti", "is.1": "Tietotyyppi: tilaviesti", "is.2": "Tilaviestin teksti", "is.h": "Esimerkki: tilaviesti", "ip.1": "Tietotyyppi: sijainti", "ip.2": "Leveysaste", "ip.3": "Pituusaste", "ip.4": "Symboli: auto", "ip.h": "Esimerkki: sijainti", "sx.h": "Yksi kutsu, monta asemaa", "sx.0": "Pääasema", "sx.7": "Käsiradio (HT)", "sx.9": "Autoasema", "sx.10": "Internet, IGate", "sx.13": "Sääasema", "dx.h": "Oma koodi kullekin radiolle ja ohjelmalle", "dx.1": "Kenwood-radiot", "dx.2": "Yaesu-radiot", "dx.3": "Icom-radiot", "dx.4": "WinAPRS", "dw.h": "Mihin sitä tarvitaan", "dw.1": "Kertoo, mikä radio tai ohjelma lähetti paketin", "dw.2": "Versio auttaa vianhaussa", "dw.3": "Jotkin radiot laittavat tähän osan sijainnista", "en.h": "APRS:n perusteet", "en.2": "Osa 1 päättyy", "fq.h": "Millä taajuuksilla", "fq.1": "Eurooppa", "fq.2": "Pohjois-Amerikka", "fq.3": "Muilla alueilla taajuudet voivat poiketa", "p.who": "Kuka lähetti", "p.what": "Millä lähetettiin", "p.how": "Mitä reittiä", "p.says": "Information field", "p.msg": "Matkalla", "p.kind": "Millaista tietoa", "w.h": "Esimerkki: WIDE1-1", "g.h": "WIDE1 ja WIDE2", "g.1": "Täydentävä digipeateri", "g.1b": "Paikallinen, lyhyt kantama", "g.2": "Laajan alueen digipeateri", "g.2b": "Hyvä paikka, laaja kuuluvuusalue", "w.any": "Yleinen alias", "w.once": "Toistaa: täydentävä digipeateri", "w.left": "Hyppyjä jäljellä: 1", "r1.h": "Esimerkki: WIDE1-1", "z.h": "Esimerkki: WIDE2-2", "z.2": "Toistaa: laajan alueen digipeateri", "z.3": "Hyppyjä jäljellä: 2", "m.h": "Kuka lähetti", "d.h": "Millä lähetettiin", "h.h": "Mitä reittiä", "kd.h": "Millaista tietoa", "q.4": "Kohde", "q.h": "Information field", "q.1": "Tilaviesti", "q.2": "Sijainti", "q.3": "Viesti", "t2.h": "Kaksi tapaa asettaa PATH", "t2.1": "Yleinen alias", "t2.2": "Nimetyt digipeaterit", "sg.h": "Yleinen alias: WIDEn-N", "sg.2": "Verkkoa ei tarvitse tuntea", "ss.h": "Nimetyt digipeaterit: reitti käsin", "ss.2": "Verkko pitää tuntea", "tr.h": "PATH jättää jäljen", "tr.1": "PATH muuttuu paketin matkan varrella", "tr.2": "ja siihen jää jälki", "st.1": "Esimerkki: Q2DIG-2", "st.2": "Esimerkki: Q2DIG-2,Q5DIG-3", "n.names": "PATH-kentässä on {0}", "n.names2": "PATH-kentässä on {0}, sitten {1}", "mx.h": "Esimerkki: Q2DIG-2,WIDE2-2", "mx.s": "Nimetty digipeateri ja yleinen alias", "mx.2": "Molemmat voivat olla samassa PATH-kentässä", "mi.h": "Esimerkki: WIDE1-1,WIDE2-1", "n.mix": "ensin {0}, sitten {1}", "n.repeated": "{0} toisti sen", "sr.h": "Lähetetty ja vastaanotettu", "sr.1": "LÄHETETTY", "sr.2": "VASTAANOTETTU", "u2.h": "Jälki jää", "u2.1": "Jälki: ketkä toistivat", "u2.2": "Kuka lähettää nyt", "r2.h": "Esimerkki: WIDE2-2", "k.digi": "DIGIPEATERI", "k.other": "TOINEN ASEMA", "k.left": "HYPPYJÄ JÄLJELLÄ", "n.once": "{0}: mikä tahansa täydentävä digipeateri voi toistaa sen", "n.swap": "{0} vaihtuu digipeaterin kutsuksi", "n.twice": "{0}: mikä tahansa laajan alueen digipeateri voi toistaa sen", "n.first": "ensimmäinen digipeateri lisää kutsunsa {0}, hyppyjä jäljellä 1", "n.second": "toinen digipeateri vaihtaa WIDE2-1:n tilalle {0}, hyppyjä jäljellä 0", "fq.4": "Eri taajuuksia"};
STR["fr"]={"title": "Masterclass NeoAPRS", "brand": "Masterclass", "mc.flag": "Partie 1 d'une série", "mc.h": "Masterclass NeoAPRS", "mc.lead": "Comment est construit un paquet APRS, et comment il trouve son chemin. D'autres parties suivront.", "mc.lang": "Langue", "prev": "Diapositive précédente", "next": "Diapositive suivante", "t.h": "Masterclass APRS", "t.sub": "Les bases", "w2.h": "Deux façons d'utiliser l'APRS", "w2.1": "Radio avec APRS intégré", "w2.2": "Ordinateur relié à la radio", "b.h": "L'APRS en bref", "b.h2": "Ce qu'on peut envoyer", "b.1": "Position", "b.2": "Messages", "b.3": "Météo", "s.h": "À quoi ressemble un paquet", "s.1": "Une courte salve de moins d'une seconde", "s.2": "Deux tonalités : 1200 et 2200 Hz", "s.play": "Écouter le son", "b.4": "Statuts, bulletins et autres", "a.1": "Des paquets courts", "a.2": "transmis en numérique", "a.3": "sur les bandes radioamateur", "a.4": "Beaucoup de radios ont l'APRS intégré", "u.h": "Comprendre l'APRS", "u.2": "Pour aller plus loin", "u.3": "Ce que contient un paquet APRS", "v.h": "Direct ou relayé", "v.1": "En direct", "v.2": "Relayé", "v.3": "Relayé plusieurs fois", "p.h": "Paquet APRS", "pk.h": "Paquet APRS", "bd.src": "Qui l'a envoyé", "bd.dst": "Quel appareil", "bd.via": "Par où il passe", "bd.typ": "Quel type de données", "bd.inf": "Les données", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Indicatif", "dv.src.2": "Suffixe de station (SSID)", "dv.dst.1": "Modèle de radio", "dv.dst.2": "Logiciel", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Envoyé en direct, sans relais", "dv.via.1": "N'importe quel digipeater peut le relayer", "dv.via.2": "Uniquement les digipeaters de votre choix", "dv.typ.1": "Position", "dv.typ.2": "Statut", "dv.typ.3": "Message", "dv.typ.4": "Objet", "dv.typ.5": "Météo", "dv.inf.1": "Message texte", "dv.inf.2": "Bulletin météo", "dv.inf.3": "Position", "sd.1": "Indicatif", "sd.2": "Suffixe de station (SSID)", "sd.h": "Source address", "dd.1": "En général les deux premières lettres", "dd.2": "Code de l'appareil", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Météo", "im.1": "Type de données : message", "im.2": "Destinataire", "im.3": "Texte du message", "im.h": "Exemple : un message", "is.1": "Type de données : statut", "is.2": "Texte du statut", "is.h": "Exemple : un statut", "ip.1": "Type de données : position", "ip.2": "Latitude", "ip.3": "Longitude", "ip.4": "Symbole : voiture", "ip.h": "Exemple : une position", "sx.h": "Un indicatif, plusieurs stations", "sx.0": "Station principale", "sx.7": "Portatif (HT)", "sx.9": "Mobile principal", "sx.10": "Internet, IGate", "sx.13": "Station météo", "dx.h": "Un code par radio ou logiciel", "dx.1": "Radios Kenwood", "dx.2": "Radios Yaesu", "dx.3": "Radios Icom", "dx.4": "WinAPRS", "dw.h": "Pourquoi c'est utile", "dw.1": "Montre quelle radio ou quel logiciel l'a envoyé", "dw.2": "La version aide au dépannage", "dw.3": "Certaines radios y mettent une partie de la position", "en.h": "Les bases de l'APRS", "en.2": "Fin de la première partie", "fq.h": "Sur quelles fréquences", "fq.1": "Europe", "fq.2": "Amérique du Nord", "fq.3": "D'autres régions peuvent utiliser d'autres fréquences", "p.who": "Qui l'a envoyé", "p.what": "Quel appareil", "p.how": "Par où il passe", "p.says": "Information field", "p.msg": "En route", "p.kind": "Quel type de données", "w.h": "Exemple : WIDE1-1", "g.h": "WIDE1 et WIDE2", "g.1": "Digipeater de proximité", "g.1b": "Local, courte portée", "g.2": "Digipeater de point haut", "g.2b": "Bon emplacement, grande couverture", "w.any": "Alias générique", "w.once": "Rôle : digipeater de proximité", "w.left": "Sauts restants : 1", "r1.h": "Exemple : WIDE1-1", "z.h": "Exemple : WIDE2-2", "z.2": "Rôle : digipeater de point haut", "z.3": "Sauts restants : 2", "m.h": "Qui l'a envoyé", "d.h": "Quel appareil", "h.h": "Par où il passe", "kd.h": "Quel type de données", "q.4": "Objet", "q.h": "Information field", "q.1": "Statut", "q.2": "Position", "q.3": "Message", "t2.h": "Deux façons de choisir le PATH", "t2.1": "Alias générique", "t2.2": "Digipeaters nommés", "sg.h": "Alias générique : WIDEn-N", "sg.2": "Pas besoin de connaître le réseau", "ss.h": "Digipeaters nommés : routage manuel", "ss.2": "Il faut connaître le réseau", "tr.h": "Le PATH laisse une trace", "tr.1": "Le PATH est réécrit en cours de route", "tr.2": "et laisse une trace", "st.1": "Exemple : Q2DIG-2", "st.2": "Exemple : Q2DIG-2,Q5DIG-3", "n.names": "le PATH désigne {0}", "n.names2": "le PATH désigne {0}, puis {1}", "mx.h": "Exemple : Q2DIG-2,WIDE2-2", "mx.s": "Digipeater nommé et alias générique", "mx.2": "Les deux peuvent être dans le même PATH", "mi.h": "Exemple : WIDE1-1,WIDE2-1", "n.mix": "{0} d'abord, puis {1}", "n.repeated": "{0} l'a relayé", "sr.h": "Envoyé et reçu", "sr.1": "ENVOYÉ", "sr.2": "REÇU", "u2.h": "La trace laissée", "u2.1": "La trace : qui l'a relayé", "u2.2": "Qui émet en ce moment", "r2.h": "Exemple : WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "AUTRE STATION", "k.left": "SAUTS RESTANTS", "n.once": "{0} : tout digipeater de proximité peut le relayer", "n.swap": "le digipeater remplace {0} par son indicatif", "n.twice": "{0} : tout digipeater de point haut peut le relayer", "n.first": "le premier digipeater insère {0}, il reste 1 saut", "n.second": "le deuxième digipeater remplace WIDE2-1 par {0}, il ne reste aucun saut", "fq.4": "Fréquences diverses"};
STR["it"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Parte 1 di una serie", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Com’è fatto un pacchetto APRS e come arriva a destinazione. Seguiranno altre parti.", "mc.lang": "Lingua", "prev": "Diapositiva precedente", "next": "Diapositiva successiva", "t.h": "Masterclass APRS", "t.sub": "Le basi", "w2.h": "Due modi di usare APRS", "w2.1": "Radio con APRS integrato", "w2.2": "Computer collegato alla radio", "b.h": "APRS in breve", "b.h2": "Cosa si può inviare", "b.1": "Posizione", "b.2": "Messaggi", "b.3": "Meteo", "s.h": "Come suona un pacchetto", "s.1": "Una breve raffica, sotto il secondo", "s.2": "Due toni: 1200 e 2200 Hz", "s.play": "Ascolta il suono", "b.4": "Stato, bollettini e altro", "a.1": "Pacchetti brevi", "a.2": "inviati in digitale", "a.3": "sulle bande radioamatoriali", "a.4": "Molte radio hanno APRS integrato", "u.h": "Capire APRS", "u.2": "Un approfondimento", "u.3": "Cosa c’è in un pacchetto APRS", "v.h": "Diretto o ripetuto", "v.1": "Diretto", "v.2": "Ripetuto", "v.3": "Ripetuto più volte", "p.h": "Pacchetto APRS", "pk.h": "Pacchetto APRS", "bd.src": "Chi lo ha inviato", "bd.dst": "Cosa lo ha inviato", "bd.via": "Come viaggia", "bd.typ": "Che tipo di dati", "bd.inf": "I dati", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Nominativo", "dv.src.2": "Identificativo di stazione (SSID)", "dv.dst.1": "Tipo di radio", "dv.dst.2": "Programma per PC", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Inviato direttamente, non ripetuto", "dv.via.1": "Qualsiasi digipeater può ripeterlo", "dv.via.2": "Solo i digipeater che scegli", "dv.typ.1": "Posizione", "dv.typ.2": "Stato", "dv.typ.3": "Messaggio", "dv.typ.4": "Oggetto", "dv.typ.5": "Meteo", "dv.inf.1": "Messaggio di testo", "dv.inf.2": "Rapporto meteo", "dv.inf.3": "Posizione", "sd.1": "Nominativo", "sd.2": "Identificativo di stazione (SSID)", "sd.h": "Source address", "dd.1": "Di solito le prime due lettere", "dd.2": "Identificativo dell’apparato", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Meteo", "im.1": "Tipo di dati: messaggio", "im.2": "Destinatario", "im.3": "Testo del messaggio", "im.h": "Esempio: un messaggio", "is.1": "Tipo di dati: stato", "is.2": "Testo dello stato", "is.h": "Esempio: uno stato", "ip.1": "Tipo di dati: posizione", "ip.2": "Latitudine", "ip.3": "Longitudine", "ip.4": "Simbolo: auto", "ip.h": "Esempio: una posizione", "sx.h": "Un nominativo, più stazioni", "sx.0": "Stazione principale", "sx.7": "Portatile (HT)", "sx.9": "Mobile principale", "sx.10": "Internet, IGate", "sx.13": "Stazione meteo", "dx.h": "Un codice per ogni radio o programma", "dx.1": "Radio Kenwood", "dx.2": "Radio Yaesu", "dx.3": "Radio Icom", "dx.4": "WinAPRS", "dw.h": "Perché è utile", "dw.1": "Mostra quale radio o programma lo ha inviato", "dw.2": "La versione aiuta nella diagnosi dei problemi", "dw.3": "Alcune radio ci mettono parte della posizione", "en.h": "Le basi di APRS", "en.2": "Fine della prima parte", "fq.h": "Su quali frequenze", "fq.1": "Europa", "fq.2": "Nord America", "fq.3": "Altre regioni possono usare altre frequenze", "p.who": "Chi lo ha inviato", "p.what": "Cosa lo ha inviato", "p.how": "Come viaggia", "p.says": "Information field", "p.msg": "In viaggio", "p.kind": "Che tipo di dati", "w.h": "Esempio: WIDE1-1", "g.h": "WIDE1 e WIDE2", "g.1": "Digipeater fill-in", "g.1b": "Locale, a corto raggio", "g.2": "Digipeater wide", "g.2b": "Buona posizione, ampia copertura", "w.any": "Alias generico", "w.once": "Tipo di digipeater: fill-in", "w.left": "Salti rimanenti: 1", "r1.h": "Esempio: WIDE1-1", "z.h": "Esempio: WIDE2-2", "z.2": "Tipo di digipeater: wide", "z.3": "Salti rimanenti: 2", "m.h": "Chi lo ha inviato", "d.h": "Cosa lo ha inviato", "h.h": "Come viaggia", "kd.h": "Che tipo di dati", "q.4": "Oggetto", "q.h": "Information field", "q.1": "Stato", "q.2": "Posizione", "q.3": "Messaggio", "t2.h": "Due modi di impostare il PATH", "t2.1": "Alias generico", "t2.2": "Nomi di digipeater specifici", "sg.h": "Alias generici: WIDEn-N", "sg.2": "Non serve conoscere la rete", "ss.h": "Digipeater specifici: instradamento manuale", "ss.2": "Serve conoscere la rete", "tr.h": "Il PATH lascia una traccia", "tr.1": "Il PATH viene riscritto mentre il pacchetto viaggia", "tr.2": "lasciando una traccia", "st.1": "Esempio: Q2DIG-2", "st.2": "Esempio: Q2DIG-2,Q5DIG-3", "n.names": "il PATH contiene {0}", "n.names2": "il PATH contiene {0}, poi {1}", "mx.h": "Esempio: Q2DIG-2,WIDE2-2", "mx.s": "Digipeater specifico e alias generico", "mx.2": "Entrambi possono stare nello stesso PATH", "mi.h": "Esempio: WIDE1-1,WIDE2-1", "n.mix": "prima {0}, poi {1}", "n.repeated": "{0} lo ha ripetuto", "sr.h": "Inviato e ricevuto", "sr.1": "INVIATO", "sr.2": "RICEVUTO", "u2.h": "Lasciare una traccia", "u2.1": "La traccia: chi lo ha ripetuto", "u2.2": "Chi sta trasmettendo ora", "r2.h": "Esempio: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "UN’ALTRA STAZIONE", "k.left": "SALTI RIMANENTI", "n.once": "{0}: qualsiasi digipeater fill-in può ripeterlo", "n.swap": "il digipeater mette il suo nominativo al posto di {0}", "n.twice": "{0}: qualsiasi digipeater wide può ripeterlo", "n.first": "il primo digipeater inserisce {0}, resta 1 salto", "n.second": "il secondo digipeater sostituisce WIDE2-1 con {0}, nessun salto rimasto", "fq.4": "Varie frequenze"};
STR["ja"]={"title": "NeoAPRS マスタークラス", "brand": "マスタークラス", "mc.flag": "シリーズ第1部", "mc.h": "NeoAPRS マスタークラス", "mc.lead": "APRSパケットの構造と、届くまでの道のり。続編も予定。", "mc.lang": "言語", "prev": "前のスライド", "next": "次のスライド", "t.h": "APRS マスタークラス", "t.sub": "基礎編", "w2.h": "APRSの使い方は2通り", "w2.1": "APRS内蔵の無線機", "w2.2": "無線機につないだパソコン", "b.h": "APRSとは", "b.h2": "送れるもの", "b.1": "位置", "b.2": "メッセージ", "b.3": "気象", "s.h": "パケットの音", "s.1": "1秒足らずの短い音", "s.2": "2つのトーン: 1200 Hzと2200 Hz", "s.play": "音を再生", "b.4": "ステータス、掲示板など", "a.1": "短いパケットを", "a.2": "デジタル信号にして", "a.3": "アマチュア無線で送る", "a.4": "多くの無線機がAPRS対応", "u.h": "APRSのしくみ", "u.2": "じっくり解説", "u.3": "APRSパケットの中身", "v.h": "直接か中継か", "v.1": "直接", "v.2": "中継", "v.3": "多段中継", "p.h": "APRSパケット", "pk.h": "APRSパケット", "bd.src": "誰が送ったか", "bd.dst": "どの機器で送ったか", "bd.via": "どう伝わるか", "bd.typ": "どんなデータか", "bd.inf": "データ本体", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "コールサイン", "dv.src.2": "SSID(局ごとの番号)", "dv.dst.1": "無線機の機種", "dv.dst.2": "パソコンのソフト", "dv.dst.1x": "Kenwood TH-D75、Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "直接送信、中継なし", "dv.via.1": "どのデジピーターでも中継可", "dv.via.2": "指定したデジピーターだけ", "dv.typ.1": "位置", "dv.typ.2": "ステータス", "dv.typ.3": "メッセージ", "dv.typ.4": "オブジェクト", "dv.typ.5": "気象", "dv.inf.1": "テキストメッセージ", "dv.inf.2": "気象レポート", "dv.inf.3": "位置", "sd.1": "コールサイン", "sd.2": "SSID(局ごとの番号)", "sd.h": "Source address", "dd.1": "通常は最初の2文字", "dd.2": "機器識別子", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "気象", "im.1": "データ種別: メッセージ", "im.2": "宛先局", "im.3": "メッセージ本文", "im.h": "例: メッセージ", "is.1": "データ種別: ステータス", "is.2": "ステータス本文", "is.h": "例: ステータス", "ip.1": "データ種別: 位置", "ip.2": "緯度", "ip.3": "経度", "ip.4": "シンボル: 車", "ip.h": "例: 位置", "sx.h": "1つのコールサインで複数の局", "sx.0": "固定局", "sx.7": "ハンディ機", "sx.9": "モービル", "sx.10": "インターネット、IGate", "sx.13": "気象局", "dx.h": "無線機・ソフトごとに固有のコード", "dx.1": "Kenwoodの無線機", "dx.2": "Yaesuの無線機", "dx.3": "Icomの無線機", "dx.4": "WinAPRS", "dw.h": "何の役に立つか", "dw.1": "どの無線機やソフトから送られたか分かる", "dw.2": "バージョンはトラブルの原因探しに役立つ", "dw.3": "位置の一部をここに入れる無線機もある", "en.h": "APRSの基礎", "en.2": "第1部おわり", "fq.h": "使われる周波数", "fq.1": "ヨーロッパ", "fq.2": "北米", "fq.3": "地域によっては別の周波数", "p.who": "誰が送ったか", "p.what": "どの機器で送ったか", "p.how": "どう伝わるか", "p.says": "Information field", "p.msg": "移動中", "p.kind": "どんなデータか", "w.h": "例: WIDE1-1", "g.h": "WIDE1とWIDE2", "g.1": "フィルインデジピーター", "g.1b": "ローカル、狭い範囲", "g.2": "広域デジピーター", "g.2b": "好立地、広範囲をカバー", "w.any": "汎用エイリアス", "w.once": "デジピーターの役割: フィルイン", "w.left": "残りホップ数: 1", "r1.h": "例: WIDE1-1", "z.h": "例: WIDE2-2", "z.2": "デジピーターの役割: 広域", "z.3": "残りホップ数: 2", "m.h": "誰が送ったか", "d.h": "どの機器で送ったか", "h.h": "どう伝わるか", "kd.h": "どんなデータか", "q.4": "オブジェクト", "q.h": "Information field", "q.1": "ステータス", "q.2": "位置", "q.3": "メッセージ", "t2.h": "PATHの設定は2通り", "t2.1": "汎用エイリアス", "t2.2": "特定のデジピーター名", "sg.h": "汎用の中継: WIDEn-N", "sg.2": "周辺のデジピーターを知らなくてよい", "ss.h": "特定のデジピーター: 経路を手で指定", "ss.2": "周辺のデジピーターを知っている必要あり", "tr.h": "PATHは足跡を残す", "tr.1": "PATHはパケットが進むたびに書き換えられ、", "tr.2": "足跡が残る", "st.1": "例: Q2DIG-2", "st.2": "例: Q2DIG-2,Q5DIG-3", "n.names": "PATHに{0}を指定", "n.names2": "PATHに{0}、次に{1}を指定", "mx.h": "例: Q2DIG-2,WIDE2-2", "mx.s": "特定のデジピーターと汎用エイリアス", "mx.2": "同じPATHに両方入れられる", "mi.h": "例: WIDE1-1,WIDE2-1", "n.mix": "まず{0}、次に{1}", "n.repeated": "{0}が中継", "sr.h": "送信と受信", "sr.1": "送信", "sr.2": "受信", "u2.h": "残された足跡", "u2.1": "足跡: 中継した局", "u2.2": "いま送信中の局", "r2.h": "例: WIDE2-2", "k.digi": "デジピーター", "k.other": "他の局", "k.left": "残りホップ数", "n.once": "{0}: どのフィルインデジピーターでも中継可", "n.swap": "{0}がデジピーターのコールサインに置き換わる", "n.twice": "{0}: どの広域デジピーターでも中継可", "n.first": "最初のデジピーターが{0}を挿入、残りホップ数1", "n.second": "2番目のデジピーターがWIDE2-1を{0}に置き換え、残りホップ数0", "fq.4": "さまざまな周波数"};
STR["nl"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Deel 1 van een serie", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Hoe een APRS-pakket is opgebouwd en hoe het zijn weg vindt. Meer delen volgen.", "mc.lang": "Taal", "prev": "Vorige dia", "next": "Volgende dia", "t.h": "Masterclass APRS", "t.sub": "De basis", "w2.h": "Twee manieren om APRS te gebruiken", "w2.1": "Radio met ingebouwde APRS", "w2.2": "Computer gekoppeld aan een radio", "b.h": "APRS in het kort", "b.h2": "Wat je kunt versturen", "b.1": "Positie", "b.2": "Berichten", "b.3": "Weer", "s.h": "Hoe een pakket klinkt", "s.1": "Een korte stoot van nog geen seconde", "s.2": "Twee tonen: 1200 en 2200 Hz", "s.play": "Geluid afspelen", "b.4": "Status, bulletins en meer", "a.1": "Korte pakketten", "a.2": "digitaal verzonden", "a.3": "via amateurradio", "a.4": "Veel radio's hebben APRS ingebouwd", "u.h": "APRS begrijpen", "u.2": "In detail", "u.3": "Wat zit er in een APRS-pakket", "v.h": "Direct of herhaald", "v.1": "Direct", "v.2": "Herhaald", "v.3": "Meerdere keren herhaald", "p.h": "APRS-pakket", "pk.h": "APRS-pakket", "bd.src": "Door wie verstuurd", "bd.dst": "Waarmee verstuurd", "bd.via": "Langs welke weg", "bd.typ": "Wat voor gegevens", "bd.inf": "De gegevens", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Roepnaam", "dv.src.2": "Stationsnummer (SSID)", "dv.dst.1": "Radiotype", "dv.dst.2": "Computerprogramma", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Direct verzonden, niet herhaald", "dv.via.1": "Elke digipeater mag het herhalen", "dv.via.2": "Alleen de digipeaters die je kiest", "dv.typ.1": "Positie", "dv.typ.2": "Status", "dv.typ.3": "Bericht", "dv.typ.4": "Object", "dv.typ.5": "Weer", "dv.inf.1": "Tekstbericht", "dv.inf.2": "Weerrapport", "dv.inf.3": "Positie", "sd.1": "Roepnaam", "sd.2": "Stationsnummer (SSID)", "sd.h": "Source address", "dd.1": "Meestal de eerste twee letters", "dd.2": "Apparaatcode", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Weer", "im.1": "Datatype: bericht", "im.2": "Geadresseerde", "im.3": "Berichttekst", "im.h": "Voorbeeld: een bericht", "is.1": "Datatype: status", "is.2": "Statustekst", "is.h": "Voorbeeld: een status", "ip.1": "Datatype: positie", "ip.2": "Breedtegraad", "ip.3": "Lengtegraad", "ip.4": "Symbool: auto", "ip.h": "Voorbeeld: een positie", "sx.h": "Eén roepnaam, meerdere stations", "sx.0": "Hoofdstation", "sx.7": "Portofoon (HT)", "sx.9": "Mobiel station", "sx.10": "Internet, IGate", "sx.13": "Weerstation", "dx.h": "Eén code per radio of programma", "dx.1": "Kenwood-radio's", "dx.2": "Yaesu-radio's", "dx.3": "Icom-radio's", "dx.4": "WinAPRS", "dw.h": "Wat heb je eraan", "dw.1": "Toont waarmee het verstuurd is", "dw.2": "De versie helpt bij het zoeken naar fouten", "dw.3": "Sommige radio's zetten hier een deel van de positie", "en.h": "De basis van APRS", "en.2": "Einde van deel 1", "fq.h": "Op welke frequenties", "fq.1": "Europa", "fq.2": "Noord-Amerika", "fq.4": "Verschillende frequenties", "fq.3": "Elders kunnen andere frequenties gelden", "p.who": "Door wie verstuurd", "p.what": "Waarmee verstuurd", "p.how": "Langs welke weg", "p.says": "Information field", "p.msg": "Onderweg", "p.kind": "Wat voor gegevens", "w.h": "Voorbeeld: WIDE1-1", "g.h": "WIDE1 en WIDE2", "g.1": "Fill-in-digipeater", "g.1b": "Lokaal, klein bereik", "g.2": "Wide-area-digipeater", "g.2b": "Goede plek, groot bereik", "w.any": "Algemene alias", "w.once": "Soort digipeater: fill-in", "w.left": "Resterende hops: 1", "r1.h": "Voorbeeld: WIDE1-1", "z.h": "Voorbeeld: WIDE2-2", "z.2": "Soort digipeater: wide-area", "z.3": "Resterende hops: 2", "m.h": "Door wie verstuurd", "d.h": "Waarmee verstuurd", "h.h": "Langs welke weg", "kd.h": "Wat voor gegevens", "q.4": "Object", "q.h": "Information field", "q.1": "Status", "q.2": "Positie", "q.3": "Bericht", "t2.h": "Twee manieren om het PATH in te stellen", "t2.1": "Algemene alias", "t2.2": "Roepnamen van digipeaters", "sg.h": "Algemene aliassen: WIDEn-N", "sg.2": "Je hoeft het netwerk niet te kennen", "ss.h": "Specifieke digipeaters: route zelf bepalen", "ss.2": "Je moet het netwerk kennen", "tr.h": "Het PATH laat een spoor na", "tr.1": "Het PATH wordt onderweg herschreven", "tr.2": "en laat zo een spoor achter", "st.1": "Voorbeeld: Q2DIG-2", "st.2": "Voorbeeld: Q2DIG-2,Q5DIG-3", "n.names": "{0} staat in het PATH", "n.names2": "{0} en daarna {1} staan in het PATH", "mx.h": "Voorbeeld: Q2DIG-2,WIDE2-2", "mx.s": "Specifieke digipeater en algemene alias", "mx.2": "Beide kunnen in hetzelfde PATH staan", "mi.h": "Voorbeeld: WIDE1-1,WIDE2-1", "n.mix": "eerst {0}, daarna {1}", "n.repeated": "{0} herhaalde het", "sr.h": "Verzonden en ontvangen", "sr.1": "VERZONDEN", "sr.2": "ONTVANGEN", "u2.h": "Een spoor achterlaten", "u2.1": "Het spoor: wie het herhaalde", "u2.2": "Wie er nu zendt", "r2.h": "Voorbeeld: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "ANDER STATION", "k.left": "RESTERENDE HOPS", "n.once": "{0}: elke fill-in-digipeater mag het herhalen", "n.swap": "de digipeater vervangt {0} door zijn roepnaam", "n.twice": "{0}: elke wide-area-digipeater mag het herhalen", "n.first": "de eerste digipeater voegt {0} in, nog 1 hop over", "n.second": "de tweede digipeater vervangt WIDE2-1 door {0}, geen hops meer over"};
STR["pt-BR"]={"title": "NeoAPRS Masterclass", "brand": "Masterclass", "mc.flag": "Parte 1 de uma série", "mc.h": "NeoAPRS Masterclass", "mc.lead": "Como um pacote APRS é montado e como ele chega ao destino. Outras partes virão.", "mc.lang": "Idioma", "prev": "Slide anterior", "next": "Próximo slide", "t.h": "Masterclass APRS", "t.sub": "O básico", "w2.h": "Duas formas de usar o APRS", "w2.1": "Rádio com APRS integrado", "w2.2": "Computador ligado ao rádio", "b.h": "APRS em resumo", "b.h2": "O que pode ser enviado", "b.1": "Posição", "b.2": "Mensagens", "b.3": "Tempo", "s.h": "Como soa um pacote", "s.1": "Uma rajada curta, de menos de um segundo", "s.2": "Dois tons: 1200 e 2200 Hz", "s.play": "Ouvir o som", "b.4": "Status, boletins e mais", "a.1": "Pacotes curtos", "a.2": "enviados digitalmente", "a.3": "nas faixas de radioamador", "a.4": "Muitos rádios já vêm com APRS", "u.h": "Entendendo o APRS", "u.2": "Em detalhes", "u.3": "O que há em um pacote APRS", "v.h": "Direto ou repetido", "v.1": "Direto", "v.2": "Repetido", "v.3": "Repetido várias vezes", "p.h": "Pacote APRS", "pk.h": "Pacote APRS", "bd.src": "Quem enviou", "bd.dst": "O que enviou", "bd.via": "Como viaja", "bd.typ": "Que tipo de dado", "bd.inf": "Os dados", "bk.src.1": "Source", "bk.src.2": "address", "bk.dst.1": "Destination", "bk.dst.2": "address", "bk.via.1": "Digipeater", "bk.via.2": "via PATH", "bk.typ.1": "Data type", "bk.typ.2": "identifier", "bk.inf.1": "Information", "bk.inf.2": "field", "dv.src.1": "Indicativo", "dv.src.2": "Sufixo da estação (SSID)", "dv.dst.1": "Modelo do rádio", "dv.dst.2": "Programa de computador", "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D", "dv.dst.2x": "NeoAPRS", "dv.via.0": "Enviado direto, sem repetição", "dv.via.1": "Qualquer digipeater pode repeti-lo", "dv.via.2": "Só os digipeaters que você escolher", "dv.typ.1": "Posição", "dv.typ.2": "Status", "dv.typ.3": "Mensagem", "dv.typ.4": "Objeto", "dv.typ.5": "Tempo", "dv.inf.1": "Mensagem de texto", "dv.inf.2": "Relatório meteorológico", "dv.inf.3": "Posição", "sd.1": "Indicativo", "sd.2": "Sufixo da estação (SSID)", "sd.h": "Source address", "dd.1": "Em geral as duas primeiras letras", "dd.2": "Identificador do equipamento", "dd.h": "Destination address", "td.h": "Data type identifier", "q.6": "Tempo", "im.1": "Tipo de dado: mensagem", "im.2": "Destinatário", "im.3": "Texto da mensagem", "im.h": "Exemplo: uma mensagem", "is.1": "Tipo de dado: status", "is.2": "Texto do status", "is.h": "Exemplo: um status", "ip.1": "Tipo de dado: posição", "ip.2": "Latitude", "ip.3": "Longitude", "ip.4": "Símbolo: carro", "ip.h": "Exemplo: uma posição", "sx.h": "Um indicativo, várias estações", "sx.0": "Estação principal", "sx.7": "Portátil (HT)", "sx.9": "Móvel principal", "sx.10": "Internet, IGate", "sx.13": "Estação meteorológica", "dx.h": "Um código por rádio ou programa", "dx.1": "Rádios Kenwood", "dx.2": "Rádios Yaesu", "dx.3": "Rádios Icom", "dx.4": "WinAPRS", "dw.h": "Para que serve", "dw.1": "Mostra qual rádio ou programa enviou", "dw.2": "A versão ajuda a diagnosticar problemas", "dw.3": "Alguns rádios colocam parte da posição aqui", "en.h": "O básico do APRS", "en.2": "Fim da primeira parte", "fq.h": "Em que frequências", "fq.1": "Europa", "fq.2": "América do Norte", "fq.3": "Outras regiões podem usar outras frequências", "p.who": "Quem enviou", "p.what": "O que enviou", "p.how": "Como viaja", "p.says": "Information field", "p.msg": "A caminho", "p.kind": "Que tipo de dado", "w.h": "Exemplo: WIDE1-1", "g.h": "WIDE1 e WIDE2", "g.1": "Digipeater fill-in", "g.1b": "Local, curto alcance", "g.2": "Digipeater regional", "g.2b": "Ponto alto, grande cobertura", "w.any": "Alias genérico", "w.once": "Tipo de digipeater: fill-in", "w.left": "Saltos restantes: 1", "r1.h": "Exemplo: WIDE1-1", "z.h": "Exemplo: WIDE2-2", "z.2": "Tipo de digipeater: regional", "z.3": "Saltos restantes: 2", "m.h": "Quem enviou", "d.h": "O que enviou", "h.h": "Como viaja", "kd.h": "Que tipo de dado", "q.4": "Objeto", "q.h": "Information field", "q.1": "Status", "q.2": "Posição", "q.3": "Mensagem", "t2.h": "Duas formas de definir o PATH", "t2.1": "Alias genérico", "t2.2": "Digipeaters pelo indicativo", "sg.h": "Alias genérico: WIDEn-N", "sg.2": "Não é preciso conhecer a rede", "ss.h": "Digipeaters pelo indicativo: rota manual", "ss.2": "É preciso conhecer a rede", "tr.h": "O PATH deixa um rastro", "tr.1": "O PATH é reescrito enquanto o pacote viaja", "tr.2": "deixando um rastro", "st.1": "Exemplo: Q2DIG-2", "st.2": "Exemplo: Q2DIG-2,Q5DIG-3", "n.names": "o PATH contém {0}", "n.names2": "o PATH contém {0} e depois {1}", "mx.h": "Exemplo: Q2DIG-2,WIDE2-2", "mx.s": "Digipeater pelo indicativo e alias genérico", "mx.2": "Os dois podem estar no mesmo PATH", "mi.h": "Exemplo: WIDE1-1,WIDE2-1", "n.mix": "{0} primeiro, depois {1}", "n.repeated": "{0} repetiu", "sr.h": "Enviado e recebido", "sr.1": "ENVIADO", "sr.2": "RECEBIDO", "u2.h": "Deixando um rastro", "u2.1": "O rastro: quem repetiu", "u2.2": "Quem está transmitindo agora", "r2.h": "Exemplo: WIDE2-2", "k.digi": "DIGIPEATER", "k.other": "OUTRA ESTAÇÃO", "k.left": "SALTOS RESTANTES", "n.once": "{0}: qualquer digipeater fill-in pode repeti-lo", "n.swap": "o indicativo do digipeater substitui {0}", "n.twice": "{0}: qualquer digipeater regional pode repeti-lo", "n.first": "o primeiro digipeater acrescenta {0}, resta 1 salto", "n.second": "o segundo digipeater troca WIDE2-1 por {0}, restam 0 saltos", "fq.4": "Várias frequências"};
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
 {ms:2600,a:0,b:0,p:`WIDE1-1`,send:0,note:["n.once","WIDE1-1"]},
 {ms:2400,a:0,b:1,p:`WIDE1-1`,send:0,note:["n.once","WIDE1-1"]},
 {ms:2600,a:1,b:1,p:`${DIGI}*`,send:1,note:["n.swap","WIDE1-1"]},
 {ms:2400,a:1,b:2,p:`${DIGI}*`,send:1,note:["n.swap","WIDE1-1"]},
 {ms:5400,a:2,b:2,p:`${DIGI}*`,send:-1,heard:1,note:null}];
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
 {ms:2600,a:0,b:0,p:`WIDE2-2`,send:0,n:2,note:["n.twice","WIDE2-2"]},
 {ms:2400,a:0,b:1,p:`WIDE2-2`,send:0,n:2,note:["n.twice","WIDE2-2"]},
 {ms:2600,a:1,b:1,p:`${D1}*,WIDE2-1`,send:1,n:1,note:["n.first",D1+"*"]},
 {ms:2400,a:1,b:2,p:`${D1}*,WIDE2-1`,send:1,n:1,note:["n.first",D1+"*"]},
 {ms:2600,a:2,b:2,p:`${D1},${D2}*`,send:2,n:0,note:["n.second",D2+"*"]},
 {ms:2400,a:2,b:3,p:`${D1},${D2}*`,send:2,n:0,note:["n.second",D2+"*"]},
 {ms:5400,a:3,b:3,p:`${D1},${D2}*`,send:-1,n:0,heard:1,note:null}];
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
// slide 3: a short message travels from the car to the house
const X3=[560,790],S3=$("s3"),P3=[{ms:1400,a:0,b:0,send:1},{ms:2600,a:0,b:1,send:1},{ms:2600,a:1,b:1,send:0,heard:1}];
let part3=0,began3=0;
function enter3(i){part3=i;began3=performance.now();const q=P3[i];
 $("w3").classList.toggle("on",!!q.send);$("ok3").classList.toggle("on",!!q.heard)}
function frame3(now){if(!S3.hidden){const q=P3[part3],u=Math.min(1,(now-began3)/q.ms);
 const e=ease(u),A=635,B=745,x=q.a===q.b?(q.a?B:A):A+(B-A)*e,y=q.a===q.b?100:100-66*Math.sin(Math.PI*e);
 $("pk3").setAttribute("transform",`translate(${x} ${y})`);
 if(u>=1)enter3((part3+1)%P3.length)}
 requestAnimationFrame(frame3)}
requestAnimationFrame(frame3);
// slide 2: the pictures take turns, each with its bullet
function cycle(i){const sl=slides[at];sl.querySelectorAll(".bul,.pic").forEach(e=>e.classList.toggle("on",Number(e.dataset.i)===i));
 const n=sl.querySelectorAll(".pic").length;ticks.push(setTimeout(()=>cycle((i+1)%n),4500))}
// the packet page keeps lighting its rows one after another
function spin(i){const sl=slides[at],big=sl.querySelector(".big"),cur=PK[i%PK.length];
 big.classList.add("focus");big.querySelectorAll(".part").forEach(x=>x.classList.toggle("hot",x.id===cur[0]));
 swap($("cap"),()=>{$("cap").textContent=words(cur[1])},true);ticks.push(setTimeout(()=>spin(i+1),2500))}
const PK=[["qa","p.who"],["qb","p.what"],["qc","p.how"],["qe","p.kind"],["qd","p.says"]];
// slide 3: one packet at 1200 baud
const snd=$("snd"),clip=new Audio();clip.preload="none";clip.src="packet-1200.wav";
function stopClip(){clip.pause();clip.currentTime=0;snd.classList.remove("on")}
function toggleClip(){if(clip.paused){clip.play().catch(()=>{});snd.classList.add("on")}else stopClip()}
snd.onclick=toggleClip;snd.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();toggleClip()}};
clip.onended=()=>snd.classList.remove("on");clip.onerror=()=>snd.classList.remove("on");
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
  $$("ok").classList.toggle("on",!!s.heard)}
 function frame(now){if(!sl.hidden){const s=cfg.parts[T.part],u=Math.min(1,(now-T.began)/s.ms),x=cfg.X[s.a]+(cfg.X[s.b]-cfg.X[s.a])*ease(u);
  $$("pk").setAttribute("transform",`translate(${Math.max(T.w/2+10,Math.min(850-T.w/2,x))} ${Y})`);if(u>=1)enter((T.part+1)%cfg.parts.length,true)}
  requestAnimationFrame(frame)}
 requestAnimationFrame(frame);sl.__enter=enter;sl.__ms=cfg.parts.reduce((a,x)=>a+x.ms,0)}
travelPage({sel:"#ttlb",suf:"_b",X:[130,430,730],waves:["w0","w1"],reach:["r0","r1"],parts:[
 {ms:2600,a:0,b:0,p:"Q2DIG-2",send:0,note:["n.names","Q2DIG-2"]},{ms:2400,a:0,b:1,p:"Q2DIG-2",send:0,note:["n.names","Q2DIG-2"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:5400,a:2,b:2,p:"Q2DIG-2*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttlc",suf:"_c",X:[100,320,540,760],waves:["w4a","w4b","w4c"],reach:["r4a","r4b","r4c"],parts:[
 {ms:2600,a:0,b:0,p:"Q2DIG-2,Q5DIG-3",send:0,note:["n.names2","Q2DIG-2","Q5DIG-3"]},{ms:2400,a:0,b:1,p:"Q2DIG-2,Q5DIG-3",send:0,note:["n.names2","Q2DIG-2","Q5DIG-3"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*,Q5DIG-3",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*,Q5DIG-3",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:2600,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.repeated","Q5DIG-3*"]},{ms:2400,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.repeated","Q5DIG-3*"]},
 {ms:5400,a:3,b:3,p:"Q2DIG-2,Q5DIG-3*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttld2",suf:"_d",X:[70,270,450,625,790],waves:["w0","w1","w2","w3"],reach:["r0","r1","r2","r3"],parts:[
 {ms:2600,a:0,b:0,p:"Q2DIG-2,WIDE2-2",send:0,note:["n.names2","Q2DIG-2","WIDE2-2"]},{ms:2400,a:0,b:1,p:"Q2DIG-2,WIDE2-2",send:0,note:["n.names2","Q2DIG-2","WIDE2-2"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*,WIDE2-2",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*,WIDE2-2",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:2600,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*,WIDE2-1",send:2,note:["n.repeated","Q5DIG-3*"]},{ms:2400,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*,WIDE2-1",send:2,note:["n.repeated","Q5DIG-3*"]},
 {ms:2600,a:3,b:3,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:3,note:["n.repeated","Q6DIG-4*"]},{ms:2400,a:3,b:4,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:3,note:["n.repeated","Q6DIG-4*"]},
 {ms:5400,a:4,b:4,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:-1,heard:1,note:null}]});
// the data type identifier page: one after the other
const KINDS=[[">","q.1"],["=","q.2"],[":","q.3"],[";","q.4"],["_","q.6"]];let kindTimer;
function payload(i){const big=$("plbig"),cap=$("plcap");clearTimeout(kindTimer);if(!big||slides[at].querySelector("#plbig")!==big)return;
 if(i===0)big._k=cap._k=undefined;const [c,k]=KINDS[i%KINDS.length];
 swap(big,()=>{big.textContent=c},true,c);swap(cap,()=>{cap.textContent=words(k)},true,k);
 kindTimer=setTimeout(()=>payload(i+1),2400)}
travelPage({sel:"#ttle",suf:"_e",X:[100,320,540,760],waves:["w0","w1","w2"],reach:["r0","r1","r2"],parts:[
 {ms:2600,a:0,b:0,p:"WIDE1-1,WIDE2-1",send:0,note:["n.mix","WIDE1-1","WIDE2-1"]},{ms:2400,a:0,b:1,p:"WIDE1-1,WIDE2-1",send:0,note:["n.mix","WIDE1-1","WIDE2-1"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*,WIDE2-1",send:1,note:["n.swap","WIDE1-1"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*,WIDE2-1",send:1,note:["n.swap","WIDE1-1"]},
 {ms:2600,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.swap","WIDE2-1"]},{ms:2400,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.swap","WIDE2-1"]},
 {ms:5400,a:3,b:3,p:"Q2DIG-2,Q5DIG-3*",send:-1,heard:1,note:null}]});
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
 return Math.max(at.length?900+1500*Math.max(...at):0,sl.querySelector("#pk")?sum(PARTS):0,sl===S4?sum(PARTS4):0,sl===S3?sum(P3):0,sl.__ms||0,
  sl.querySelector(".pic")?4500*sl.querySelectorAll(".pic").length:0,big&&big.dataset.loop!==undefined?700+2500*PK.length:0,sl.querySelector("#plbig")?300+2400*KINDS.length:0)}
function waitNext(){const last=at===slides.length-1,sl=slides[at],b=$("next");b.disabled=last||!seen.has(sl);
 if(!last&&b.disabled)ticks.push(setTimeout(()=>{seen.add(sl);b.disabled=false},playMs(sl)));else seen.add(sl)}
function open(n){const prev=at;const flipFrom=slides[at].querySelector("#recv")?.getBoundingClientRect(),was={};slides[at].querySelectorAll("[data-blk]").forEach(e=>was[e.dataset.blk]=e.getBoundingClientRect());stopClip();at=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.hidden=i!==at);
 $("no").textContent=`${at+1} / ${slides.length}`;$("prev").disabled=at===0;
 ticks.forEach(clearTimeout);ticks=[];waitNext();
 const steps=[...slides[at].querySelectorAll(".step")];steps.forEach(s=>s.classList.remove("on","fade"));
 const big=slides[at].querySelector(".big");if(big){big.classList.remove("focus");big.querySelectorAll(".part").forEach(p=>p.classList.remove("hot"))}
 steps.forEach(s=>ticks.push(setTimeout(()=>{s.classList.add("on");if(s.dataset.mk){const m=slides[at].querySelector(".mini");m.querySelectorAll("tspan[data-k]").forEach(x=>x.classList.toggle("on",x.dataset.k===s.dataset.mk))}
  if(s.dataset.hl){big.classList.add("focus");big.querySelectorAll(".part").forEach(p=>p.classList.toggle("hot",p.id===s.dataset.hl||(!!p.id&&p.id===s.dataset.hl2)))}},300+1500*Number(s.dataset.at))));
 if(big){const end=300+1500*(Math.max(...steps.map(x=>Number(x.dataset.at)))+3);
  ticks.push(setTimeout(()=>big.dataset.loop!==undefined?0:big.classList.remove("focus"),end));if(big.dataset.loop!==undefined)ticks.push(setTimeout(()=>spin(0),700))}
 if(slides[at].querySelector("#pk"))enter(0);
 if(slides[at]===S4)enter4(0);
 if(slides[at]===S3)enter3(0);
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
 if(slides[at].querySelector("#plbig")){["plbig","plcap"].forEach(id=>$(id).classList.add("soft","out"));ticks.push(setTimeout(()=>payload(0),300))}
 if($("cap")&&slides[at].contains($("cap")))$("cap").classList.add("soft","out");fitText(slides[at]);drawLinks(slides[at])}
// the list of boxes: a click opens that box's deep dive; every deep-dive page has a way back
const HUB=slides.findIndex(x=>x.hasAttribute("data-hub"));
function dive(g){const i=slides.findIndex(x=>x.dataset.sec===g.dataset.go);if(i>=0)open(i)}
addEventListener("click",e=>{const g=e.target.closest("[data-go]");if(g)dive(g)});
addEventListener("keydown",e=>{const g=e.target.closest&&e.target.closest("[data-go]");if(g&&(e.key==="Enter"||e.key===" ")){e.preventDefault();dive(g)}});
slides.forEach((x,i)=>{if(HUB<0||i<=HUB)return;const slot=x.querySelector(".brand>span:last-child");if(!slot)return;
 const b=document.createElement("button");b.className="back";b.setAttribute("aria-label",words("pk.h"));
 [1,2,3,4,5].forEach(n=>{const q=document.createElement("span");q.className="sq";q.style.background=`var(--c${n})`;b.appendChild(q)});b.onclick=()=>open(HUB);slot.replaceWith(b)});
$("prev").onclick=()=>open(at-1);$("next").onclick=()=>open(at+1);
addEventListener("keydown",e=>{if(e.key==="ArrowRight"&&!$("next").disabled)open(at+1);if(e.key==="ArrowLeft")open(at-1)});
open(Number(location.hash.slice(1)||1)-1);

document.querySelectorAll(".langs [data-lang]").forEach(b=>{b.onclick=()=>{setLang(b.dataset.lang);mark();history.replaceState(null,"",location.pathname+"?lang="+b.dataset.lang)}});
function mark(){document.querySelectorAll(".langs [data-lang]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.lang===LANG)))}
mark();
