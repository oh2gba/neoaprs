"""The words of the tray menu and its notifications in the page's nine languages.

The language is the system's, chosen as the page chooses from the browser's languages: the first
that is one of these, whole (`pt-BR`) or by its language (`de-AT` is `de`, `pt` is `pt-BR`); else
English."""

import locale
import os
import subprocess
import sys
from collections.abc import Iterable, Mapping

ENGLISH: Mapping[str, str] = {
    "open": "Open NeoAPRS",
    "browser": "Open in browser",
    "autostart": "Start at sign-in",
    "support": "Collect support logs",
    "stop_quit": "Stop and quit",
    "quit_keeps": "Quit (NeoAPRS keeps running as a service)",
    "quit": "Quit",
    "support_saved": "Support file saved: {name}",
    "support_failed": "The support file could not be made",
    "not_stopped": "NeoAPRS did not stop",
    "autostart_failed": "Start at sign-in could not be changed",
}

WORDS: Mapping[str, Mapping[str, str]] = {
    "en": ENGLISH,
    "de": {
        "open": "NeoAPRS öffnen",
        "browser": "Im Browser öffnen",
        "autostart": "Bei der Anmeldung starten",
        "support": "Support-Protokolle sammeln",
        "stop_quit": "Stoppen und beenden",
        "quit_keeps": "Beenden (NeoAPRS läuft als Dienst weiter)",
        "quit": "Beenden",
        "support_saved": "Support-Datei gespeichert: {name}",
        "support_failed": "Die Support-Datei konnte nicht erstellt werden",
        "not_stopped": "NeoAPRS wurde nicht gestoppt",
        "autostart_failed": "Der Start bei der Anmeldung konnte nicht geändert werden",
    },
    "es": {
        "open": "Abrir NeoAPRS",
        "browser": "Abrir en el navegador",
        "autostart": "Abrir al iniciar sesión",
        "support": "Reunir registros para soporte",
        "stop_quit": "Detener y salir",
        "quit_keeps": "Salir (NeoAPRS sigue funcionando como servicio)",
        "quit": "Salir",
        "support_saved": "Archivo de soporte guardado: {name}",
        "support_failed": "No se pudo crear el archivo de soporte",
        "not_stopped": "NeoAPRS no se detuvo",
        "autostart_failed": "No se pudo cambiar el arranque al iniciar sesión",
    },
    "fi": {
        "open": "Avaa NeoAPRS",
        "browser": "Avaa selaimessa",
        "autostart": "Käynnistä kirjauduttaessa",
        "support": "Kokoa lokit tukea varten",
        "stop_quit": "Pysäytä ja lopeta",
        "quit_keeps": "Lopeta (NeoAPRS jatkaa palveluna)",
        "quit": "Lopeta",
        "support_saved": "Tukitiedosto tallennettu: {name}",
        "support_failed": "Tukitiedostoa ei voitu tehdä",
        "not_stopped": "NeoAPRS ei pysähtynyt",
        "autostart_failed": "Käynnistystä kirjauduttaessa ei voitu muuttaa",
    },
    "fr": {
        "open": "Ouvrir NeoAPRS",
        "browser": "Ouvrir dans le navigateur",
        "autostart": "Démarrer à l'ouverture de session",
        "support": "Rassembler les journaux pour le support",
        "stop_quit": "Arrêter et quitter",
        "quit_keeps": "Quitter (NeoAPRS continue comme service)",
        "quit": "Quitter",
        "support_saved": "Fichier de support enregistré : {name}",
        "support_failed": "Le fichier de support n'a pas pu être créé",
        "not_stopped": "NeoAPRS ne s'est pas arrêté",
        "autostart_failed": "Le démarrage à l'ouverture de session n'a pas pu être changé",
    },
    "it": {
        "open": "Apri NeoAPRS",
        "browser": "Apri nel browser",
        "autostart": "Avvia all'accesso",
        "support": "Raccogli i log per l'assistenza",
        "stop_quit": "Ferma ed esci",
        "quit_keeps": "Esci (NeoAPRS resta attivo come servizio)",
        "quit": "Esci",
        "support_saved": "File per l'assistenza salvato: {name}",
        "support_failed": "Non è stato possibile creare il file per l'assistenza",
        "not_stopped": "NeoAPRS non si è fermato",
        "autostart_failed": "Non è stato possibile cambiare l'avvio all'accesso",
    },
    "ja": {
        "open": "NeoAPRS を開く",
        "browser": "ブラウザーで開く",
        "autostart": "サインイン時に起動",
        "support": "サポート用のログを集める",
        "stop_quit": "停止して終了",
        "quit_keeps": "終了 (NeoAPRS はサービスとして動作を続けます)",
        "quit": "終了",
        "support_saved": "サポート用ファイルを保存しました: {name}",
        "support_failed": "サポート用ファイルを作成できませんでした",
        "not_stopped": "NeoAPRS が停止しませんでした",
        "autostart_failed": "サインイン時の起動を変更できませんでした",
    },
    "nl": {
        "open": "NeoAPRS openen",
        "browser": "Openen in de browser",
        "autostart": "Starten bij aanmelden",
        "support": "Logs voor ondersteuning verzamelen",
        "stop_quit": "Stoppen en afsluiten",
        "quit_keeps": "Afsluiten (NeoAPRS blijft draaien als dienst)",
        "quit": "Afsluiten",
        "support_saved": "Ondersteuningsbestand opgeslagen: {name}",
        "support_failed": "Het ondersteuningsbestand kon niet worden gemaakt",
        "not_stopped": "NeoAPRS is niet gestopt",
        "autostart_failed": "Starten bij aanmelden kon niet worden gewijzigd",
    },
    "pt-BR": {
        "open": "Abrir o NeoAPRS",
        "browser": "Abrir no navegador",
        "autostart": "Iniciar ao entrar",
        "support": "Reunir logs para o suporte",
        "stop_quit": "Parar e sair",
        "quit_keeps": "Sair (o NeoAPRS continua como serviço)",
        "quit": "Sair",
        "support_saved": "Arquivo de suporte salvo: {name}",
        "support_failed": "Não foi possível criar o arquivo de suporte",
        "not_stopped": "O NeoAPRS não parou",
        "autostart_failed": "Não foi possível mudar o início ao entrar",
    },
}


def language(tags: Iterable[str]) -> str:
    """Return the code of the first tag that is one of WORDS, whole or by its language; `en` if none is."""
    for tag in tags:
        wanted = tag.replace("_", "-").split(".")[0].split("@")[0]
        if not wanted or wanted in ("C", "POSIX"):
            continue
        whole = next((code for code in WORDS if code.lower() == wanted.lower()), None)
        if whole:
            return whole
        near = next((code for code in WORDS if code.split("-")[0] == wanted.split("-")[0].lower()), None)
        if near:
            return near
    return "en"


def _windows_tags() -> list[str]:
    import ctypes

    lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined, unused-ignore]
    name = locale.windows_locale.get(lcid)
    return [name] if name else []


def _macos_tags() -> list[str]:
    done = subprocess.run(  # noqa: S603
        ["/usr/bin/defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True, timeout=5, check=False
    )
    return [part.strip(' "') for part in done.stdout.strip("()\n ").replace("\n", "").split(",") if part.strip(' "')]


def system_tags(platform: str = sys.platform, environ: Mapping[str, str] = os.environ) -> list[str]:
    """The system's languages, most wanted first; [] when it says none."""
    tags: list[str] = []
    try:
        if platform == "win32":
            tags = _windows_tags()
        elif platform == "darwin":
            tags = _macos_tags()
    except (OSError, subprocess.SubprocessError, AttributeError):
        tags = []
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        tags += [part for part in environ.get(name, "").split(":") if part]
    return tags


def for_system() -> Mapping[str, str]:
    return WORDS[language(system_tags())]
