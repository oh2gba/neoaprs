# Security

## Reporting a fault

Please do not open a public issue for a security fault. Write to **neo@oh2gba.eu**, or use GitHub's private report: the **Security** tab of this repository, **Report a vulnerability**.

Say what you found, how to reproduce it, and which version of NeoAPRS you ran (Settings, the Update check group, or `neoaprs --version`). You get an answer by e-mail, and the fix comes in a release. Tell us if you want to be credited, and by which name.

## In scope

- NeoAPRS itself: the program, its web page, the desktop app, and the installers and packages on the release page.
- The update: Update now, the signed `SHA256SUMS` and the files it checks.
- The project's server at neo.oh2gba.eu: the update check, Neo, Sked and the files it serves.

## Not in scope

- What APRS is by design: packets on the air and on APRS-IS are public and carry no authentication, so a station can send under any call.
- Programs NeoAPRS carries or talks to (Direwolf, Mercury, Hamlib, an APRS-IS server, a map or traffic service): report those to their own projects. Tell us too if NeoAPRS should take a fixed version.
- A computer that is already in someone else's hands, and a page opened to the network with its access key given away.

Only the latest release gets fixes.
