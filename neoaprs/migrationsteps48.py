"""Migration 48: Notify me of (Messages, Chats), the pop-up and the command each have their own tick.

A released step is never edited, nor are the constants it uses. It reads only the database."""

import logging
import sqlite3

log = logging.getLogger(__name__)

# The default alert command of the versions before 0.40: a notification and the system's sound. Both ran
# for a message, so the pop-up (now silent, NeoAPRS's own) takes their place.
_DEFAULT_LINUX48 = 't=$(printf \'%s\' "$NEOAPRS_TITLE" | sed \'s/&/\\&amp;/g;s/</\\&lt;/g;s/>/\\&gt;/g\'); b=$(printf \'%s\' "$NEOAPRS_TEXT" | sed \'s/&/\\&amp;/g;s/</\\&lt;/g;s/>/\\&gt;/g\'); (notify-send -- "$t" "$b" 2>/dev/null || kdialog --title "$t" --passivepopup "$b" 10); paplay /usr/share/sounds/freedesktop/stereo/message-new-instant.oga'
_DEFAULT_WINDOWS48 = "$null=[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];$null=[Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom.XmlDocument,ContentType=WindowsRuntime];$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);$t=$x.GetElementsByTagName('text');$t.Item(0).InnerText=$env:NEOAPRS_TITLE;$t.Item(1).InnerText=$env:NEOAPRS_TEXT;[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe').Show([Windows.UI.Notifications.ToastNotification]::new($x));[System.Media.SystemSounds]::Asterisk.Play()"
_V27_LINUX48 = '(notify-send -- "$NEOAPRS_TITLE" "$NEOAPRS_TEXT" 2>/dev/null || kdialog --title "$NEOAPRS_TITLE" --passivepopup "$NEOAPRS_TEXT" 10); paplay /usr/share/sounds/freedesktop/stereo/message-new-instant.oga'


def _setting48(db: sqlite3.Connection, key: str) -> str | None:
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return None if row is None else str(row[0])


def _put48(db: sqlite3.Connection, key: str, value: str) -> None:
    stored = _setting48(db, key)
    if stored is None:
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, value))
    elif stored != value:
        db.execute("UPDATE settings SET value = ?, rev = rev + 1 WHERE key = ?", (value, key))


def _off48(value: str | None) -> bool:
    return value is not None and value.strip().lower() in ("0", "false", "no", "off")


def _v48(db: sqlite3.Connection) -> None:
    """The alert command of old was the one thing that told: its default a notification and a sound, or a command of the operator's own. Now the pop-up (`messages/alert_popup`, silent, by NeoAPRS itself) and the command
    (`messages/alert_command_on`) are two ticks, the command's default is empty, and `messages/alert` and `messages/chat_alert` say what is told of. What was kept stays: no stored command, or the default one, becomes the pop-up
    ticked and the command empty and unticked (the stored default is deleted); a command of the operator's own stays, ticked, with the pop-up unticked; an empty command, which ran nothing, leaves both unticked. A Notify me that was
    off silenced the chat as well: Chats is off with it. One INFO line in the log says what was done."""
    command = _setting48(db, "messages/alert_command")
    if command is None or command.strip() in (_DEFAULT_LINUX48, _DEFAULT_WINDOWS48, _V27_LINUX48):
        if command is not None:
            db.execute("DELETE FROM settings WHERE key = 'messages/alert_command'")
        choice = "the default command is now the pop-up"
    elif command.strip() == "":
        _put48(db, "messages/alert_popup", "false")
        choice = "the command was empty: no pop-up, no command"
    else:
        _put48(db, "messages/alert_popup", "false")
        _put48(db, "messages/alert_command_on", "true")
        choice = "the operator's own command stays, ticked, without the pop-up"
    if _off48(_setting48(db, "messages/alert")) and not _off48(_setting48(db, "messages/chat_alert")):
        _put48(db, "messages/chat_alert", "false")
    log.info("notifications made again: %s", choice)
