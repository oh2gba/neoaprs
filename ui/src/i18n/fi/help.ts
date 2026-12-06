// This translation has not yet been reviewed by a native-speaking ham; corrections are welcome.
import type { help as source } from "@/i18n/en/help";
import type { Message } from "@/i18n/message";

export const help: Record<keyof typeof source, Message> = {
  "help.close": "Sulje",
  "help.copy": "Kopioi",
  "help.copied": "Kopioitu",
  "help.me": "Tämä asema",
  "help.picture.object":
    "Asemasi lähettää kohteen, toistimen taajuuksineen, ja se näkyy lähellä olevien asemien kartoilla.",
  "help.picture.bulletin":
    "Asemasi lähettää tiedotteen, BLN1, ja se näkyy jokaisen sen kuulevan aseman ilmoitustaululla.",
  "help.picture.bulletingroup":
    "Asemasi lähettää ryhmätiedotteen, BLN3HAMS, ja se näkyy HAMS-ryhmää seuraavien asemien ilmoitustaululla.",
  "help.picture.beacon": "Asemasi lähettää sijaintinsa aina välillä ja näkyy muiden kartalla.",
  "help.picture.path":
    "Pakettisi lähtee reitillä WIDE1-1,WIDE2-1: ensin lähellä oleva täydentävä digipeateri toistaa sen, sitten laajan alueen digipeateri.",
  "help.picture.status": "Tilasi, QRV 145.500, näkyy asemasi alla muiden kartalla.",
  "help.picture.range":
    "Digipeaterin kantaman sisällä oleva auto tavoittaa sen, ja digipeateri toistaa paketin toiselle kantamansa asemalle.",
  "help.picture.request":
    "Asema pyytää paikallista tietoa, ja asemasi vastaa kohteella, jota se pitää tallessa pyyntöön asti.",
  "help.picture.ssid": "Yksi kutsu, YOURCALL, kolmelle asemalle: pelkkä kutsu on talo, -9 auto, -10 iGate.",
  "help.picture.symbol": "Valitset auton symboleista, ja muut näkevät auton kartallaan.",
  "help.picture.network":
    "NeoAPRS:ää ajava tietokone, joka on verkon kautta yhteydessä puhelimeen, tablettiin ja kannettavaan, jotka avaavat sen sivun.",
  "help.picture.accesskey":
    "Avain kirjoitetaan puhelimeen kerran; sen jälkeen puhelin avaa sivun ja pysyy kirjautuneena.",
  "help.picture.igate": "Auton paketti kulkee radiolla iGatelle, joka välittää sen internetiin, APRS-IS:ään.",
  "help.picture.radius":
    "Kartta, jonka keskellä on asema: tarkka kartta ulottuu sen ympärillä olevaan ympyrään, maailmankartta loppuun.",
  "help.picture.position": "GPS antaa autollesi sen sijainnin, ja majakat seuraavat sitä matkan varrella.",
  "help.picture.digipeater":
    "Auto lähettää WIDE1-1 reitissään; asemasi toistaa sen kutsullasi sen tilalla, ja laajan alueen digipeateri vie sen eteenpäin.",
  "help.picture.logs": "Lokitiedosto, joka lähtee liitteenä sähköpostissa.",
  "help.picture.beaconoff": "Asemasi lähettää majakan, odottaa aina yhtä kauan ja lähettää seuraavan.",
  "help.picture.internet":
    "APRS-IS lähettää karttasi säteen sisällä olevat asemat, ja ne näkyvät kartallasi pisteviivarenkaan kanssa.",
  "help.picture.channels":
    "Radiolla kuultu asema saa radion lajin merkinnän, Packet; internetistä tullut saa merkinnän APRS-IS ja pisteviivarenkaan.",
  "help.picture.mercury": "Mercury-signaalisi nousee ylös ja tulee alas kaukana asemalla, jolla on myös Mercury.",
  "help.picture.scope":
    "Kaukainen asema lähettää: vesiputous näyttää sen kehyksen merkityllä kaistalla, ja vastaanottotaso on hyvällä alueella.",
  "help.picture.tworadios":
    "Packet-radiosi tavoittaa lähellä olevan auton; Mercury-radiosi kaukaisen aseman signaalilla, joka nousee ylös ja tulee alas.",
  "help.picture.gated": "iGate lähettää internetistä, APRS-IS:stä, tulleen paketin radiotielle, ja radiosi kuulee sen.",
  "help.picture.dummy": "Keksityt asemat katkoviivakehyksessä kuulevat asemasi ja vastaavat sille.",
  "help.picture.notifications": "Asemalta tulee viesti, ja tämä laite soittaa äänen ja näyttää ilmoituksen.",
  "help.picture.encrypt":
    "Sinulla ja toisella asemalla on toistenne avaimet: viestisi lähtee lukittuna, ja se asema lukee sen.",
  "help.picture.qru":
    "Asemasi pyytää paikallista tietoa, ja lähellä oleva palvelinasema vastaa kohteillaan, toistimella ja tapahtumalla.",
  "help.not_copied": "Ei kopioitu",

  "help.install.label": "Sovellus",
  "help.install.title": "Avaa NeoAPRS omassa ikkunassaan ja kuvakkeella",
  "help.install.button": "Asenna sovellus",

  "help.https.label": "Asenna varmenne",
  "help.https.download": "Lataa varmenne",
  "help.https.for_device": "laitteelle",
  "help.https.fingerprint": "Sormenjälki",
  "help.https.or_just": "Tai vain {link} ja jatka varoituksesta huolimatta.",
  "help.https.open_secure": "avaa suojattu sivu",
  "help.https.install_title": "Asenna varmenne laitteelle",

  "help.cert.android1":
    'Avaa Asetukset → Tietoturva → Salaus ja tunnistetiedot → Asenna varmenne → CA-varmenne (tai hae asetuksista "CA-varmenne").',
  "help.cert.android2": 'Napauta "Asenna silti" ja valitse {file} Latauksista.',
  "help.cert.android3": "Avaa suojattu sivu uudelleen.",
  "help.cert.ios1": "Avaa tämä sivu Safarissa, napauta Lataa varmenne ja Salli.",
  "help.cert.ios2": "Avaa Asetukset → Profiili ladattu → Asenna.",
  "help.cert.ios3":
    'Avaa Asetukset → Yleiset → Tietoja → Varmenteen luotettavuusasetukset ja kytke päälle "NeoAPRS local CA".',
  "help.cert.windows1": "Avaa {file} → Asenna varmenne → Nykyinen käyttäjä tai Paikallinen tietokone → Seuraava.",
  "help.cert.windows2":
    'Valitse "Aseta kaikki varmenteet seuraavaan arkistoon" → Selaa → Luotetut varmenteen myöntäjät → Seuraava → Valmis.',
  "help.cert.windows3": "Käynnistä selain uudelleen.",
  "help.cert.mac1": "Avaa Avainnippu ja tuo {file} järjestelmän avainnippuun (Arkisto → Tuo kohteita).",
  "help.cert.mac2": 'Kaksoisnapsauta "NeoAPRS local CA", avaa Luottamus ja valitse Luota aina.',
  "help.cert.mac3": "Käynnistä selain uudelleen.",
  "help.cert.linux1": "Avaa Asetukset → Tietosuoja ja turvallisuus → Turvallisuus → Hallitse varmenteita → Myöntäjät.",
  "help.cert.linux2":
    'Napsauta Tuo, valitse {file} ja rastita "Luota tähän varmenteeseen verkkosivustojen tunnistamisessa".',
  "help.cert.linux3": "Käynnistä selain uudelleen.",
  "help.cert.firefox1": "Avaa Asetukset → Tietosuoja ja turvallisuus → Varmenteet → Näytä varmenteet → Myöntäjät.",
  "help.cert.firefox2":
    'Napsauta Tuo, valitse {file} ja rastita "Luota tähän myöntäjään verkkosivustojen tunnistamisessa".',

  "help.popup.title": "Salli ilmoitukset",
  "help.popup.title_in": "Salli ilmoitukset selaimessa {browser}",
  "help.popup.secure_page": "Avaa suojattu sivu: {link}",
  "help.popup.remove_warning": "Poista selaimen varoitus",
  "help.popup.keep_http": "Tai jatka http:llä",
  "help.popup.firefox1":
    'Avaa uusi välilehti, kirjoita {config} ja paina Enter, napsauta sitten "Hyväksy riski ja jatka".',
  "help.popup.firefox2": "Hae {key}.",
  "help.popup.firefox3a":
    'Jos sitä ei ole, valitse "String" ja napsauta "+". Kirjoita tämä ja napsauta valintamerkkiä:',
  "help.popup.firefox3b": "Jos siinä on jo tekstiä, lisää loppuun pilkku ja tämä.",
  "help.popup.chromium1": "Avaa uusi välilehti ja liitä tämä osoitekenttään:",
  "help.popup.chromium2": 'Kirjoita tämä kenttään ja aseta sen vieressä oleva valinta tilaan "Enabled":',
  "help.popup.chromium3": 'Napsauta alareunassa "Relaunch".',
  "help.popup.back": "Palaa tänne ja paina {reload}",
  "help.popup.reload": "Lataa uudelleen",
  "help.popup.phone":
    "Puhelimet näyttävät ilmoituksia vain https-sivuille, eikä tämä sivu ole sellainen. Ääni ja välilehden hälytys toimivat täällä.",
  "help.popup.other":
    "Tämä selain ei voi sallia ilmoituksia tälle osoitteelle. Ääni ja välilehden hälytys toimivat täällä. Firefox, Chrome ja Edge tietokoneella voivat sallia ne.",
  "help.popup.still": "Jos ilmoitus ei vieläkään näy",
  "help.popup.flatpak":
    "Flatpakina asennettu Firefox (KDE) tarvitsee nämä kaksi komentoa päätteessä ja sitten Firefoxin uudelleenkäynnistyksen:",

  "help.update.title": "NeoAPRS {version} on saatavilla",
  "help.update.installed": "Käytössäsi on NeoAPRS {version}",
  "help.update.news": "Uutta",
  "help.update.news_link": "Uutta versiossa {version}",
  "help.update.news_loading": "Haetaan uutta…",
  "help.update.news_failed": "Uutta ei voitu hakea; julkaisusivulla se on:",
  "help.update.notes_title": "Uutta NeoAPRS:n versiossa {version}",
  "help.update.notes_since": "NeoAPRS:n version {version} jälkeen",
  "help.update.updated": "Päivitetty versioon NeoAPRS {version}",
  "help.update.now": "Päivitä nyt",
  "help.update.retry": "Yritä uudelleen",
  "help.update.cancel": "Peruuta",
  "help.update.downloading": "Ladataan… {percent} %",
  "help.update.downloading_size": "Ladataan… {mb} MB",
  "help.update.verifying": "Tarkistetaan latausta…",
  "help.update.installing": "Asennetaan…",
  "help.update.restarting": "NeoAPRS käynnistyy uudelleen hetken kuluttua",
  "help.update.restarting_installer": "Asennetaan… NeoAPRS käynnistyy uudelleen hetken kuluttua",
  "help.update.reconnecting": "NeoAPRS käynnistyy uudelleen",
  "help.update.problem.download": "Päivitystä ei voitu ladata. Yritä uudelleen tai lataa se projektin sivulta.",
  "help.update.problem.unverified":
    "Tätä päivitystä ei voitu tarkistaa, joten mitään ei asennettu. Lataa se projektin sivulta.",
  "help.update.problem.checksum":
    "Lataus ei ole julkaisun tiedosto, joten se poistettiin eikä mitään asennettu. Yritä uudelleen.",
  "help.update.problem.install": "Päivitystä ei voitu asentaa. Päivitä käsin.",
  "help.update.problem.no_restart":
    "Päivitys on asennettu, mutta NeoAPRS ei käynnistynyt uudelleen. Sulje NeoAPRS ja käynnistä se uudelleen.",
  "help.update.by_hand": "Tai päivitä käsin",
  "help.update.steps": "Näin päivität",
  "help.update.restart_service": "Käynnistä palvelu uudelleen",
  "help.update.restart": "Sulje NeoAPRS ja käynnistä se uudelleen",
  "help.update.win.download": "Lataa asennusohjelma",
  "help.update.win.run": "Suorita se. Asetuksesi ja viestisi säilyvät.",
  "help.update.win.restart": "Kun se on valmis, NeoAPRS käynnistyy uudelleen.",
  "help.update.appimage.download": "Lataa uusi AppImage",
  "help.update.appimage.executable": "Tee siitä suoritettava (tiedoston ominaisuuksissa tai päätteessä)",
  "help.update.appimage.start": "Sulje NeoAPRS ja käynnistä uusi tiedosto vanhan sijaan",
  "help.update.appimage.service": "Palvelu käynnistää vanhan tiedoston: suorita tämä kerran uuden tiedoston kansiossa",
  "help.update.appimage.delete_old": "Poista sitten vanha tiedosto, {name}",
  "help.update.deb.download": "Lataa paketti",
  "help.update.deb.download_here": "Lataa tietokoneellesi sopiva paketti julkaisusivulta",
  "help.update.deb.install": "Asenna se kansiosta, johon lataasit sen (se kysyy salasanaasi)",
  "help.update.deb.service": "Palvelu käynnistyy itse uudelleen. Jos se silti näyttää vanhan version:",
  "help.update.container.new_image":
    "Kontti päivitetään uudella levykuvalla: asetuksesi ja viestisi säilyvät sen datataltiossa",
  "help.update.container.compose": "Käynnistetty compose-tiedostolla: sen kansiossa",
  "help.update.container.run":
    "Käynnistetty docker runilla: hae levykuva, poista sitten kontti ja aja sama rivi uudelleen",
  "help.update.macos.download": "Lataa uusi sovellus",
  "help.update.macos.replace": "Sulje NeoAPRS, avaa lataus ja vedä NeoAPRS Ohjelmat-kansioon vanhan tilalle",
  "help.update.macos.start": "Käynnistä NeoAPRS uudelleen Ohjelmat-kansiosta",
  "help.update.source.pull": "Kloonin kansiossa",
  "help.update.source.sync": "Päivitä ympäristö ajan tasalle",
  "help.update.release_page": "Hae uusi versio julkaisusivulta",
};
