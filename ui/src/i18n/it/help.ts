import type { help as en } from "@/i18n/en/help";
import type { Message } from "@/i18n/message";

export const help: Readonly<Record<keyof typeof en, Message>> = {
  "help.close": "Chiudi",
  "help.copy": "Copia",
  "help.copied": "Copiato",
  "help.me": "Mia stazione",
  "help.picture.object":
    "La tua stazione invia un oggetto, un ripetitore con la sua frequenza, e compare sulle mappe delle stazioni vicine.",
  "help.picture.bulletin":
    "La tua stazione invia un bollettino, BLN1, e compare nella bacheca di ogni stazione che lo riceve.",
  "help.picture.bulletingroup":
    "La tua stazione invia un bollettino di gruppo, BLN3HAMS, e compare nella bacheca delle stazioni che seguono il gruppo HAMS.",
  "help.picture.beacon": "La tua stazione invia la sua posizione a intervalli e compare sulla mappa degli altri.",
  "help.picture.path":
    "Il tuo pacchetto parte con il percorso WIDE1-1,WIDE2-1: prima lo ripete un digipeater di riempimento vicino, poi uno ad ampia copertura.",
  "help.picture.status": "Il tuo stato, QRV 145.500, compare sotto la tua stazione sulla mappa degli altri.",
  "help.picture.range":
    "Un’auto entro la portata del digipeater lo raggiunge, e il digipeater ripete il pacchetto a un’altra stazione nella sua portata.",
  "help.picture.request":
    "Una stazione chiede info locali, e la tua stazione risponde con l’oggetto che tiene finché non viene chiesto.",
  "help.picture.ssid":
    "Un nominativo, YOURCALL, per tre stazioni: quello semplice è una casa, -9 un’auto, -10 un iGate.",
  "help.picture.symbol": "Scegli l’auto tra i simboli, e gli altri vedono un’auto sulla loro mappa.",
  "help.picture.network":
    "Il computer su cui gira NeoAPRS, collegato in rete a un telefono, un tablet e un portatile che aprono la sua pagina.",
  "help.picture.accesskey":
    "La chiave si digita una volta su un telefono; poi il telefono apre la pagina e resta connesso.",
  "help.picture.igate": "Il pacchetto di un’auto va via radio a un iGate, che lo passa a internet, APRS-IS.",
  "help.picture.radius":
    "Una mappa con la stazione al centro: la mappa dettagliata arriva fino al cerchio intorno, la mappa del mondo per il resto.",
  "help.picture.position": "Un GPS dà alla tua auto la sua posizione, e i beacon la seguono lungo la strada.",
  "help.picture.digipeater":
    "Un’auto trasmette con WIDE1-1; la tua stazione lo ripete col tuo nominativo al suo posto, e il digipeater ad ampia copertura lo porta oltre.",
  "help.picture.logs": "Un file di log che parte allegato a una mail.",
  "help.picture.beaconoff": "La tua stazione invia un beacon, aspetta sempre lo stesso tempo e invia il successivo.",
  "help.picture.internet":
    "APRS-IS invia le stazioni entro il raggio della tua mappa, e compaiono sulla tua mappa con un anello punteggiato.",
  "help.picture.channels":
    "Una stazione sentita via radio porta l’etichetta del tipo di radio, Packet; una da internet porta APRS-IS e un anello punteggiato.",
  "help.picture.mercury":
    "Il tuo segnale Mercury sale e ridiscende molto lontano, presso una stazione che ha anche Mercury.",
  "help.picture.scope":
    "Una stazione lontana trasmette: la cascata mostra il suo frame nella banda segnata, e il livello di ricezione sta nell’intervallo giusto.",
  "help.picture.tworadios":
    "La tua radio packet raggiunge un’auto vicina; la tua radio Mercury una stazione lontana con un segnale che sale e ridiscende.",
  "help.picture.gated": "Un iGate mette in aria un pacchetto da internet, APRS-IS, e la tua radio lo riceve.",
  "help.picture.dummy": "Stazioni inventate, nella cornice tratteggiata, sentono la tua stazione e le rispondono.",
  "help.picture.notifications":
    "Arriva un messaggio di una stazione, e questo dispositivo riproduce un suono e mostra una notifica.",
  "help.picture.encrypt":
    "Tu e l’altra stazione avete ciascuno la chiave dell’altro: il tuo messaggio parte chiuso col lucchetto, e quella stazione lo legge.",
  "help.picture.qru":
    "La tua stazione chiede info locali, e una stazione server vicina risponde con i suoi oggetti, un ripetitore e un evento.",
  "help.not_copied": "Non copiato",

  "help.install.label": "App",
  "help.install.title": "Apri NeoAPRS in una finestra propria, con un’icona",
  "help.install.button": "Installa l’app",

  "help.https.label": "Installa il certificato",
  "help.https.download": "Scarica il certificato",
  "help.https.for_device": "per",
  "help.https.fingerprint": "Impronta",
  "help.https.or_just": "Oppure {link} e prosegui nonostante l’avviso.",
  "help.https.open_secure": "apri la pagina sicura",
  "help.https.install_title": "Installa il certificato su un dispositivo",

  "help.cert.android1":
    "Apri Impostazioni → Sicurezza → Crittografia e credenziali → Installa un certificato → Certificato CA (o cerca “certificato CA” nelle impostazioni).",
  "help.cert.android2": "Tocca “Installa comunque” e scegli {file} da Download.",
  "help.cert.android3": "Apri di nuovo la pagina sicura.",
  "help.cert.ios1": "Apri questa pagina in Safari, tocca Scarica il certificato e Consenti.",
  "help.cert.ios2": "Apri Impostazioni → Profilo scaricato → Installa.",
  "help.cert.ios3":
    "Apri Impostazioni → Generali → Info → Impostazioni attendibilità certificati e attiva “NeoAPRS local CA”.",
  "help.cert.windows1": "Apri {file} → Installa certificato → Utente corrente o Computer locale → Avanti.",
  "help.cert.windows2":
    "Scegli “Inserisci tutti i certificati nel seguente archivio” → Sfoglia → Autorità di certificazione radice attendibili → Avanti → Fine.",
  "help.cert.windows3": "Riavvia il browser.",
  "help.cert.mac1": "Apri Accesso Portachiavi e importa {file} nel portachiavi Sistema (File → Importa elementi).",
  "help.cert.mac2": "Fai doppio clic su “NeoAPRS local CA”, apri Affidabilità e scegli Considera sempre attendibile.",
  "help.cert.mac3": "Riavvia il browser.",
  "help.cert.linux1": "Apri Impostazioni → Privacy e sicurezza → Sicurezza → Gestisci certificati → Autorità.",
  "help.cert.linux2":
    "Fai clic su Importa, scegli {file} e spunta “Considera attendibile questo certificato per identificare siti web”.",
  "help.cert.linux3": "Riavvia il browser.",
  "help.cert.firefox1": "Apri Impostazioni → Privacy e sicurezza → Certificati → Mostra certificati → Autorità.",
  "help.cert.firefox2":
    "Fai clic su Importa, scegli {file} e spunta “Considera attendibile questa CA per identificare siti web”.",

  "help.popup.title": "Attiva le notifiche",
  "help.popup.title_in": "Attiva le notifiche in {browser}",
  "help.popup.secure_page": "Apri la pagina sicura: {link}",
  "help.popup.remove_warning": "Togli l’avviso del browser",
  "help.popup.keep_http": "Oppure resta su http",
  "help.popup.firefox1":
    "Apri una nuova scheda, digita {config}, premi Invio e fai clic su “Accetta il rischio e continua”.",
  "help.popup.firefox2": "Cerca {key}.",
  "help.popup.firefox3a":
    "Se non c’è, scegli “Stringa” e fai clic su “+”. Inserisci questo e fai clic sul segno di spunta:",
  "help.popup.firefox3b": "Se ha già del testo, aggiungi una virgola e questo alla fine.",
  "help.popup.chromium1": "Apri una nuova scheda e incolla questo nella barra degli indirizzi:",
  "help.popup.chromium2": "Nella casella inserisci questo e imposta la scelta accanto su “Enabled”:",
  "help.popup.chromium3": "Fai clic su “Relaunch” in basso.",
  "help.popup.back": "Torna qui e {reload}",
  "help.popup.reload": "Ricarica",
  "help.popup.phone":
    "I telefoni mostrano le notifiche solo per le pagine https, e questa non lo è. Il suono e l’avviso nella scheda funzionano qui.",
  "help.popup.other":
    "Questo browser non permette di attivare le notifiche per questo indirizzo. Il suono e l’avviso nella scheda funzionano qui. Firefox, Chrome ed Edge su un computer possono attivarle.",
  "help.popup.still": "Se la notifica ancora non compare",
  "help.popup.flatpak":
    "Firefox installato come Flatpak (KDE) richiede questi due comandi in un terminale, poi un riavvio di Firefox:",

  "help.update.title": "NeoAPRS {version} è disponibile",
  "help.update.installed": "Hai NeoAPRS {version}",
  "help.update.news": "Novità",
  "help.update.news_link": "Novità della {version}",
  "help.update.news_loading": "Recupero delle novità…",
  "help.update.news_failed": "Le novità non si sono potute recuperare; le ha la pagina della versione:",
  "help.update.notes_title": "Novità di NeoAPRS {version}",
  "help.update.notes_since": "Da NeoAPRS {version}",
  "help.update.updated": "Aggiornato a NeoAPRS {version}",
  "help.update.now": "Aggiorna ora",
  "help.update.retry": "Riprova",
  "help.update.cancel": "Annulla",
  "help.update.downloading": "Download in corso… {percent} %",
  "help.update.downloading_size": "Download in corso… {mb} MB",
  "help.update.verifying": "Verifica del download…",
  "help.update.installing": "Installazione…",
  "help.update.restarting": "NeoAPRS si riavvia tra un attimo",
  "help.update.restarting_installer": "Installazione… NeoAPRS si riavvia tra un attimo",
  "help.update.reconnecting": "NeoAPRS si sta riavviando",
  "help.update.problem.download":
    "Non è stato possibile scaricare l’aggiornamento. Riprova, oppure scaricalo dalla pagina del progetto.",
  "help.update.problem.unverified":
    "Non è stato possibile verificare questo aggiornamento, quindi non è stato installato nulla. Scaricalo dalla pagina del progetto.",
  "help.update.problem.checksum":
    "Il download non è il file della versione pubblicata: è stato eliminato e non è stato installato nulla. Riprova.",
  "help.update.problem.install": "Non è stato possibile installare l’aggiornamento. Aggiorna a mano.",
  "help.update.problem.no_restart":
    "L’aggiornamento è installato, ma NeoAPRS non si è riavviato. Chiudi NeoAPRS e riaprilo.",
  "help.update.by_hand": "Oppure aggiorna a mano",
  "help.update.steps": "Come aggiornare",
  "help.update.restart_service": "Riavvia il servizio",
  "help.update.restart": "Chiudi NeoAPRS e riaprilo",
  "help.update.win.download": "Scarica il programma di installazione",
  "help.update.win.run": "Eseguilo. Le tue impostazioni e i messaggi restano.",
  "help.update.win.restart": "Alla fine NeoAPRS si riapre.",
  "help.update.appimage.download": "Scarica la nuova AppImage",
  "help.update.appimage.executable": "Rendila eseguibile (nelle proprietà del file, o in un terminale)",
  "help.update.appimage.start": "Chiudi NeoAPRS e avvia il nuovo file al posto del vecchio",
  "help.update.appimage.service": "Un servizio avvia il vecchio file: esegui questo una volta nella cartella del nuovo",
  "help.update.appimage.delete_old": "Poi elimina il vecchio file, {name}",
  "help.update.deb.download": "Scarica il pacchetto",
  "help.update.deb.download_here": "Scarica il pacchetto per il tuo computer dalla pagina della versione",
  "help.update.deb.install": "Installalo dalla cartella in cui l’hai scaricato (chiede la tua password)",
  "help.update.deb.service": "Il servizio si riavvia da solo. Se mostra ancora la vecchia versione:",
  "help.update.container.new_image":
    "Un container si aggiorna con una nuova immagine: le tue impostazioni e i messaggi restano nel suo volume di dati",
  "help.update.container.compose": "Avviato con un file compose: nella sua cartella",
  "help.update.container.run":
    "Avviato con docker run: scarica l’immagine, poi rimuovi il container ed esegui di nuovo la stessa riga",
  "help.update.macos.download": "Scarica la nuova app",
  "help.update.macos.replace":
    "Chiudi NeoAPRS, apri il download e trascina NeoAPRS in Applicazioni al posto della vecchia",
  "help.update.macos.start": "Avvia di nuovo NeoAPRS da Applicazioni",
  "help.update.source.pull": "Nella cartella del clone",
  "help.update.source.sync": "Aggiorna l’ambiente",
  "help.update.release_page": "Prendi la nuova versione dalla pagina della versione",
};
