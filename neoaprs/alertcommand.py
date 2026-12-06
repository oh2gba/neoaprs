"""The pop-up NeoAPRS shows itself for each platform.

Title, sender and text reach the script in NEOAPRS_TITLE, NEOAPRS_FROM and NEOAPRS_TEXT, never
in the command line. Linux uses a shell line; Windows a PowerShell script on stdin.
"""

import sys

# Escape & < > so that notification servers do not render a station's text as markup.
_MARKUP = r"sed 's/&/\&amp;/g;s/</\&lt;/g;s/>/\&gt;/g'"
# The pop-up carries the hint that asks for no sound: one alert is one sound, the page's or the window's own.
LINUX_POPUP = (
    f"""t=$(printf '%s' "$NEOAPRS_TITLE" | {_MARKUP}); b=$(printf '%s' "$NEOAPRS_TEXT" | {_MARKUP}); """
    '(notify-send -a NeoAPRS -h boolean:suppress-sound:true -- "$t" "$b" 2>/dev/null || kdialog --title "$t" --passivepopup "$b" 10)'
)
# The title and the text are read from the environment, never embedded in the script.
WINDOWS_POPUP = (
    "$null=[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];$null=[Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom.XmlDocument,ContentType=WindowsRuntime];"
    "$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);$t=$x.GetElementsByTagName('text');"
    "$t.Item(0).InnerText=$env:NEOAPRS_TITLE;$t.Item(1).InnerText=$env:NEOAPRS_TEXT;"
    "$a=$x.CreateElement('audio');$a.SetAttribute('silent','true');$null=$x.DocumentElement.AppendChild($a);"
    "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe').Show([Windows.UI.Notifications.ToastNotification]::new($x))"
)
POPUP_COMMAND = WINDOWS_POPUP if sys.platform == "win32" else LINUX_POPUP


# Windows PowerShell decodes a redirected standard input in the console's OEM code page, so the
# operator's command (a user folder or a file name with accents) goes in the environment, which is
# UTF-16, and the one line on standard input is ASCII. Its output is UTF-8, as it is read.
SCRIPT_VARIABLE = "NEOAPRS_SCRIPT"
POWERSHELL_RUN = (
    "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);. ([scriptblock]::Create($env:NEOAPRS_SCRIPT))\n"
)
