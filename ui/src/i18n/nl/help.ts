// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { help as source } from "@/i18n/en/help";
import type { Message } from "@/i18n/message";

export const help: Record<keyof typeof source, Message> = {
  "help.close": "Sluiten",
  "help.copy": "Kopiëren",
  "help.copied": "Gekopieerd",
  "help.me": "Dit station",
  "help.picture.object":
    "Je station verzendt een object, een repeater met zijn frequentie, en het verschijnt op de kaarten van de stations in de buurt.",
  "help.picture.bulletingroup":
    "Je station verzendt een groepsbulletin, BLN3HAMS, en het verschijnt op het bord van de stations die de groep HAMS volgen.",
  "help.picture.bulletin":
    "Je station verzendt een bulletin, BLN1, en het verschijnt op het bord van elk station dat het hoort.",
  "help.picture.beacon": "Je station verzendt zijn positie om de zoveel tijd en verschijnt op de kaart van de anderen.",
  "help.picture.path":
    "Je pakket gaat uit met het pad WIDE1-1,WIDE2-1: eerst herhaalt een fill-in-digipeater in de buurt het, dan een wide-digipeater.",
  "help.picture.status": "Je status, QRV 145.500, staat op de kaart van de anderen onder je station.",
  "help.picture.range":
    "Een auto binnen het bereik van de digipeater bereikt hem, en de digipeater herhaalt het pakket naar een ander station in zijn bereik.",
  "help.picture.request":
    "Een station vraagt om lokale info, en je station antwoordt met het object dat het bewaart tot erom gevraagd wordt.",
  "help.picture.ssid":
    "Eén roepnaam, YOURCALL, voor drie stations: de kale roepnaam is een huis, -9 een auto, -10 een iGate.",
  "help.picture.symbol": "Je kiest de auto uit de symbolen, en de anderen zien een auto op hun kaart.",
  "help.picture.network":
    "De computer waarop NeoAPRS draait, via het netwerk verbonden met een telefoon, een tablet en een laptop die zijn pagina openen.",
  "help.picture.accesskey":
    "De sleutel wordt één keer op een telefoon ingetypt; daarna opent de telefoon de pagina en blijft ingelogd.",
  "help.picture.igate":
    "Het pakket van een auto gaat via de radio naar een iGate, die het doorgeeft aan internet, APRS-IS.",
  "help.picture.radius":
    "Een kaart met het station in het midden: de detailkaart reikt tot de cirkel eromheen, de wereldkaart doet de rest.",
  "help.picture.position": "Een GPS geeft je auto zijn positie, en de bakens volgen hem onderweg.",
  "help.picture.digipeater":
    "Een auto zendt met WIDE1-1 in zijn pad; je station herhaalt het met jouw roepnaam op die plek, en de wide-digipeater neemt het over.",
  "help.picture.logs": "Een logbestand dat als bijlage met een e-mail meegaat.",
  "help.picture.beaconoff": "Je station verzendt een baken, wacht steeds even lang en verzendt dan het volgende.",
  "help.picture.internet":
    "APRS-IS stuurt de stations binnen de straal van je kaart, en ze verschijnen op je kaart met een gestippelde ring.",
  "help.picture.channels":
    "Een via de radio gehoord station krijgt het label van de soort radio, Packet; een van internet krijgt APRS-IS en een gestippelde ring.",
  "help.picture.mercury":
    "Je Mercury-signaal stijgt op en komt ver weg weer neer, bij een station dat ook Mercury heeft.",
  "help.picture.scope":
    "Een station ver weg zendt: de waterval toont zijn frame in de gemarkeerde band, en het ontvangstniveau staat in het goede gebied.",
  "help.picture.tworadios":
    "Je packetradio bereikt een auto in de buurt; je Mercury-radio een station ver weg via een signaal dat opstijgt en weer neerkomt.",
  "help.picture.gated": "Een iGate zet een pakket van internet, APRS-IS, in de lucht, en je radio hoort het.",
  "help.picture.dummy": "Verzonnen stations, in het onderbroken kader, horen je station en geven het antwoord.",
  "help.picture.notifications":
    "Er komt een bericht van een station binnen, en dit apparaat speelt een geluid af en toont een melding.",
  "help.picture.encrypt":
    "Jij en het andere station hebben elk de sleutel van de ander: je bericht gaat op slot de lucht in, en dat station leest het.",
  "help.picture.qru":
    "Je station vraagt om lokale info, en een serverstation in de buurt antwoordt met zijn objecten, een repeater en een evenement.",
  "help.not_copied": "Niet gekopieerd",

  "help.install.label": "App",
  "help.install.title": "NeoAPRS in een eigen venster openen, met een pictogram",
  "help.install.button": "App installeren",

  "help.https.label": "Certificaat installeren",
  "help.https.download": "Certificaat downloaden",
  "help.https.for_device": "voor",
  "help.https.fingerprint": "Vingerafdruk",
  "help.https.or_just": "Of {link} en ga ondanks de waarschuwing door.",
  "help.https.open_secure": "open gewoon de beveiligde pagina",
  "help.https.install_title": "Certificaat op een apparaat installeren",

  "help.cert.android1":
    "Open Instellingen → Beveiliging → Versleuteling en inloggegevens → Een certificaat installeren → CA-certificaat (of zoek in de instellingen naar “CA-certificaat”).",
  "help.cert.android2": "Tik op “Toch installeren” en kies {file} uit Downloads.",
  "help.cert.android3": "Open de beveiligde pagina opnieuw.",
  "help.cert.ios1": "Open deze pagina in Safari, tik op Certificaat downloaden en op Sta toe.",
  "help.cert.ios2": "Open Instellingen → Profiel gedownload → Installeer.",
  "help.cert.ios3":
    "Open Instellingen → Algemeen → Info → Certificaatvertrouwensinstellingen en zet “NeoAPRS local CA” aan.",
  "help.cert.windows1": "Open {file} → Certificaat installeren → Huidige gebruiker of Lokale computer → Volgende.",
  "help.cert.windows2":
    "Kies “Alle certificaten in het onderstaande archief opslaan” → Bladeren → Vertrouwde basiscertificeringsinstanties → Volgende → Voltooien.",
  "help.cert.windows3": "Start de browser opnieuw.",
  "help.cert.mac1":
    "Open Sleutelhangertoegang en importeer {file} in de sleutelhanger Systeem (Archief → Importeer onderdelen).",
  "help.cert.mac2": "Dubbelklik op “NeoAPRS local CA”, open Vertrouw en kies Vertrouw altijd.",
  "help.cert.mac3": "Start de browser opnieuw.",
  "help.cert.linux1": "Open Instellingen → Privacy en beveiliging → Beveiliging → Certificaten beheren → Instanties.",
  "help.cert.linux2":
    "Klik op Importeren, kies {file} en vink “Dit certificaat vertrouwen voor het identificeren van websites” aan.",
  "help.cert.linux3": "Start de browser opnieuw.",
  "help.cert.firefox1":
    "Open Instellingen → Privacy & Beveiliging → Certificaten → Certificaten bekijken → Autoriteiten.",
  "help.cert.firefox2":
    "Klik op Importeren, kies {file} en vink “Deze CA vertrouwen voor het identificeren van websites” aan.",

  "help.popup.title": "Meldingen inschakelen",
  "help.popup.title_in": "Meldingen inschakelen in {browser}",
  "help.popup.secure_page": "Open de beveiligde pagina: {link}",
  "help.popup.remove_warning": "Browserwaarschuwing verwijderen",
  "help.popup.keep_http": "Of bij http blijven",
  "help.popup.firefox1":
    "Open een nieuw tabblad, typ {config} en druk op Enter; klik dan op “Het risico aanvaarden en doorgaan”.",
  "help.popup.firefox2": "Zoek naar {key}.",
  "help.popup.firefox3a": "Staat het er niet, kies dan “Tekenreeks” en klik op “+”. Vul dit in en klik op het vinkje:",
  "help.popup.firefox3b": "Staat er al tekst, zet er dan een komma en dit achter.",
  "help.popup.chromium1": "Open een nieuw tabblad en plak dit in de adresbalk:",
  "help.popup.chromium2": "Vul dit in het vak in en zet de keuze ernaast op “Enabled”:",
  "help.popup.chromium3": "Klik onderaan op “Relaunch”.",
  "help.popup.back": "Kom hier terug en klik op {reload}",
  "help.popup.reload": "Opnieuw laden",
  "help.popup.phone":
    "Telefoons tonen meldingen alleen voor https-pagina's, en deze pagina is er geen. Het geluid en het signaal op het tabblad werken hier wel.",
  "help.popup.other":
    "Deze browser kan meldingen voor dit adres op geen enkele manier toestaan. Het geluid en het signaal op het tabblad werken hier wel. Firefox, Chrome en Edge op een computer kunnen dat wel.",
  "help.popup.still": "Als de melding nog steeds niet verschijnt",
  "help.popup.flatpak":
    "Voor Firefox, geïnstalleerd als Flatpak (KDE), zijn deze twee opdrachten in een terminal nodig, en daarna een herstart van Firefox:",

  "help.update.title": "NeoAPRS {version} is beschikbaar",
  "help.update.installed": "Je hebt NeoAPRS {version}",
  "help.update.news": "Wat is er nieuw",
  "help.update.news_link": "Nieuw in {version}",
  "help.update.news_loading": "Wijzigingen ophalen…",
  "help.update.news_failed": "De wijzigingen konden niet worden opgehaald; ze staan op de releasepagina:",
  "help.update.notes_title": "Nieuw in NeoAPRS {version}",
  "help.update.notes_since": "Sinds NeoAPRS {version}",
  "help.update.updated": "Bijgewerkt naar NeoAPRS {version}",
  "help.update.now": "Nu bijwerken",
  "help.update.retry": "Opnieuw proberen",
  "help.update.cancel": "Annuleren",
  "help.update.downloading": "Downloaden… {percent} %",
  "help.update.downloading_size": "Downloaden… {mb} MB",
  "help.update.verifying": "Download controleren…",
  "help.update.installing": "Installeren…",
  "help.update.restarting": "NeoAPRS start zo opnieuw",
  "help.update.restarting_installer": "Installeren… NeoAPRS start zo opnieuw",
  "help.update.reconnecting": "NeoAPRS start opnieuw",
  "help.update.problem.download":
    "De update kon niet worden gedownload. Probeer het opnieuw of download hem van de projectpagina.",
  "help.update.problem.unverified":
    "Deze update kon niet worden gecontroleerd, dus er is niets geïnstalleerd. Download hem van de projectpagina.",
  "help.update.problem.checksum":
    "De download is niet het bestand van de release, dus hij is verwijderd en er is niets geïnstalleerd. Probeer het opnieuw.",
  "help.update.problem.install": "De update kon niet worden geïnstalleerd. Werk NeoAPRS handmatig bij.",
  "help.update.problem.no_restart":
    "De update is geïnstalleerd, maar NeoAPRS is niet opnieuw gestart. Sluit NeoAPRS af en start het opnieuw.",
  "help.update.by_hand": "Of handmatig bijwerken",
  "help.update.steps": "Zo werk je bij",
  "help.update.restart_service": "Start de service opnieuw",
  "help.update.restart": "Sluit NeoAPRS af en start het opnieuw",
  "help.update.win.download": "Download het installatieprogramma",
  "help.update.win.run": "Voer het uit. Je instellingen en berichten blijven bewaard.",
  "help.update.win.restart": "Als het klaar is, start NeoAPRS weer.",
  "help.update.appimage.download": "Download de nieuwe AppImage",
  "help.update.appimage.executable": "Maak hem uitvoerbaar (in de eigenschappen van het bestand, of in een terminal)",
  "help.update.appimage.start": "Sluit NeoAPRS af en start het nieuwe bestand in plaats van het oude",
  "help.update.appimage.service": "Een service start het oude bestand: voer dit één keer uit in de map van het nieuwe",
  "help.update.appimage.delete_old": "Verwijder daarna het oude bestand, {name}",
  "help.update.deb.download": "Download het pakket",
  "help.update.deb.download_here": "Download het pakket voor je computer van de releasepagina",
  "help.update.deb.install":
    "Installeer het vanuit de map waarin je het hebt gedownload (er wordt om je wachtwoord gevraagd)",
  "help.update.deb.service": "De service start vanzelf opnieuw. Toont hij nog de oude versie:",
  "help.update.container.new_image":
    "Een container wordt bijgewerkt met een nieuwe image: je instellingen en berichten blijven in het datavolume",
  "help.update.container.compose": "Gestart met een compose-bestand: in de map ervan",
  "help.update.container.run":
    "Gestart met docker run: haal de image op, verwijder dan de container en voer dezelfde regel opnieuw uit",
  "help.update.macos.download": "Download de nieuwe app",
  "help.update.macos.replace":
    "Sluit NeoAPRS af, open de download en sleep NeoAPRS naar Apps, in de plaats van de oude",
  "help.update.macos.start": "Start NeoAPRS weer vanuit Apps",
  "help.update.source.pull": "In de map van de clone",
  "help.update.source.sync": "Werk de omgeving bij",
  "help.update.release_page": "Haal de nieuwe versie van de releasepagina",
};
