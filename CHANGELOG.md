# Changelog

## Unreleased

- **Neo:** always gets your whole station summary with a question.

## 0.44.1

- **Repeating:** a query held back on a slow radio is told as a query, not as a message for you.

## 0.44.0

- **Map:** two more looks in the Layers box, Street and Aerial; and Fireworks, a short burst where a packet comes in.
- **Log and support file:** your user name, home folder, computer name and adapters' serial numbers are no longer in them.
- **Map, own receiver:** its address is set on this computer only.
- **Neo:** its (i) says plainly what goes with a line; your conversation has a key of its own.
- **Timetable:** a row's frequency opens the radio's frequency menu.
- **NeoAPRS server:** support files are kept 7 days, not 30.
- **Setup guide:** the tick Connect to the NeoAPRS server; nothing is asked of that server before the guide is finished.
- **Manual:** a new page, What leaves your computer.
- **Releases:** the old install script is no longer attached.

## 0.43.0

- **Radio:** a radio with Radio control can follow a timetable of frequencies; tick Timetable in its frequency menu.
- **Add radio:** Packet, VHF/UHF and Packet, HF are separate headings; the On HF tick is gone.
- **Map, Ships:** ships from Open Waters, no key needed; AISStream closes at the end of 2026, and stations using it move over by themselves.
- **Neo:** answers in every version, in the words of your language; its (i) shows how a line travels.
- **Update:** the Update button opens the window at once; What's new can be moved and shows every version since yours.
- **On this computer:** a page opened from NeoAPRS no longer asks for the key after 30 days.
- **Languages:** the words radio amateurs use, in all nine languages.

## 0.42.2

- **Linux and macOS:** the window shows the page. 0.42.1 was not published: there it stayed empty.

## 0.42.1

- Tightened security.
- **On this computer:** the page opens from NeoAPRS itself: its window, Open in browser, or `neoaprs open`.
- **Other devices:** the page is reached over https only; the same access key, typed once more. The tick for the secure connection is gone.
- **Settings, Update check:** one tick turns off all contact with the NeoAPRS server; help is then an e-mail to neo@oh2gba.eu.

## 0.42.0

- UI fixes.
- **My station:** power, height, gain and direction of the antenna for each radio.
- **Send on:** one list of radios beside the button, the same on every tab; an object can be put on a radio of your choice.
- **Help:** a picture behind every (i) of E-mail, Nearby, Bulletins and Objects.
- **Stations, Packets:** start typing and it goes to the search field.
- **Sked:** the word Connected says where it is connected, or why not.
- **Neo:** its (i) says who writes the answers and what goes with a line.
- **Internet:** the update check, Sked and Neo no longer run out of time where IPv6 does not get through.

## 0.41.0

- **Sked:** the test board is back, above the chat: plan a test, join one, see the past ones; times follow the UTC setting.
- [HG7WHD] **Radio menu:** the menu and its frequency list fit their words.
- **Nearby, Statistics:** Nearby without the explaining lines; the sections of Statistics fold like the others.
- **Neo:** a reply the developer writes himself shows under his call.
- **Languages:** the words radio amateurs use, in eight languages.

## 0.40.4

- Fixes.
- [EA8EE] **Messages:** a station only ever worked on one radio is written to on that radio again.
- **Logs:** every list of packets runs newest last and follows its end.
- **E-mail:** the box to write in comes first.

## 0.40.3

- UI fixes.
- [HG7WHD] **Sked:** a line no longer comes twice.

## 0.40.2

- **Windows:** after several updates the window stayed empty and NeoAPRS did not come up; an update now clears the files of earlier versions.
- [HG7WHD] **Frequencies:** the suggested 10 m dial is 28.1850 MHz USB.
- [IK2XYA] **Chats:** a day line, what each chat is in its top bar, right-click copies a line's text or call.
- **Settings:** the Internet filter has its (i); right-click, Collapse all works in the NeoAPRS window too.
- **Messages:** the + opens its window again; a clearer line above Sked and Neo.
- **Packets:** an opened packet no longer has the Raw part.
- **Mercury:** a message that gets no ack is no longer retried by WIDE1-1,WIDE2-2; it keeps the radio's path.

## 0.40.0

- [OH2DPN] [OK1MDX] **Messages:** a CQ chat per radio, overheard chats as one conversation, Delete all, Sked, and any conversation as a card on the map.
- **Neo:** a new conversation for questions and feedback; Feedback and Help open it.
- [HG7WHD] [OK1MDX] **Paths:** a message learns its path from what is heard, its ack goes back the same way, a gateway repeats an unanswered message.
- **Path builder:** Radio only is a tick, and the builder lists the digipeaters the radio heard.
- **E-mail:** goes the way you choose, a radio or the Internet, and you keep a list of who may mail you.
- [IK2XYA] **Mercury:** Mercury 1.9.27; a long packet is packed, two can share a frame, and stations take turns. Both stations need 0.40.0.
- [OH2DPN] [OH2GAX] **Map:** four looks of the base map; show stations by radio and by kind.
- [OK1MDX] **Top bar:** a click on a radio opens its menu, with Beacon now and Send status now.
- **Notifications:** choose what alerts you and with which sound; the pop-up is silent.
- [HG7WHD] [EA8EE] **Settings:** Radio set-up in parts, the phone link as text, a window for the APRS-IS filter.
- **Packets:** one line per packet and radio; a Mic-E packet shows its radio, comment and status.
- [HG7WHD] **Dummy radio:** its made-up stations go when it goes.
- **Sked:** versions before 0.40.0 can read but not write.
- **Downloads:** the manual says how to verify a download; an Android app (experimental).

## 0.36.0

- **New:** each radio has its own Path, in its box in Settings, Radio; beacon, status, objects, Ask around and Local info go by it.
- **New:** a gateway that already sent a message's ack sends that ack again for a retried copy, without crossing the slow radio again.
- **Changed:** the gateway answers your station's own call: a packet with your call in its path crosses to the gateway's other radio.
- **Changed:** a gateway's former own call, like OH2GBA-15, no longer makes a packet cross.
- **Changed:** one gateway per station, chosen with two radio lists in the Repeating tab; a gateway made earlier keeps the first one that was on.
- **Changed:** making a gateway sends your beacon on both of its radios.
- **Changed:** a Mercury radio has a path, WIDE1-1 by default, so its beacon now asks for one hop.
- **Changed:** an object has no path of its own; it goes by each radio's path, and a path kept on an object is dropped.
- **Changed:** Ask around and Local info have no Path field; they go by each radio's path.
- **Changed:** a beacon, status or object too long for a Mercury or LoRa radio with its path is sent with its text shortened.
- **Changed:** the ack of a message that came through a digipeater or an iGate waits a few seconds, until its other copies are over.
- **Fixed:** every copy of an answer through the gateway goes back the same way, also by a call without an SSID.
- **Fixed:** in the Packets list a packet the digipeater or the gateway sent on stands above the packet it came from.
- **Fixed:** the support file no longer damages the packet lines of messages in its log.

## 0.35.0

- **New:** the path builder is made again: a picture of the packet's way, one PATH field, the digipeaters heard, and buttons for fill-in and wide-area.
- **New:** the Packets tab shows each packet in its parts: source, destination by its program's name, the path as blocks, type and data.
- **New:** Show raw in the Packets tab gives each packet as the text that went over the air, remembered on this device.
- **New:** a LoRa radio and a Packet radio on HF can repeat for nearby stations, as Mercury can: one tick in the Repeating tab.
- **New:** the desktop app's window on Linux and Windows plays NeoAPRS's chime for a new message, a station alert and the HF tests chat.
- **Changed:** every path field has one Default, and the path builder a Default button that puts the field back to it.
- **Changed:** the Default path is WIDE2-2 for every symbol, WIDE1-1 on LoRa and on Packet on HF; a path you set yourself stays.
- **Changed:** the path builder warns of a path that is not recommended (WIDE3-3, RELAY, more than two hops) instead of refusing it.
- **Changed:** on Mercury, LoRa and HF the digipeater is a plain tick; a Wide set there before becomes Fill-in.
- **Changed:** in Messages the Route button is called Path.
- **Changed:** a radio's box in Settings: type and status on top, then Spectrum, PSK Reporter and Terminal, and Set-up last.
- **Changed:** the lines around the boxes in Settings are thicker.
- **Changed:** the Masterclass link stands beside the NeoAPRS name; Feedback is the last button of the top bar.
- **Changed:** the RX only switch blinks also when the system asks for less animation.
- **Fixed:** a message went out on the wrong radio after the radio that heard the station changed band.

## 0.34.0

- **New:** the window zooms with Ctrl + and Ctrl -.
- **New:** your own objects can be paused and resumed.
- **New:** Radio control can also set the radio's mode each time you choose a frequency.
- **Changed:** Settings: dropdowns, fields and their buttons line up in every box, the buttons one width.
- **Changed:** buttons have a grey fill, so they stand out.
- **Changed:** the rigctld and flrig address fields show the usual address.
- **Changed:** the PSK Reporter box shows when it last reported.
- **Changed:** RX only stands out more and blinks now and again.

## 0.33.0

- **New:** a Masterclass link in the top bar opens the Masterclass in your language; on a phone it and Feedback are under More.
- **New:** stations that run NeoAPRS are marked on the map, in the Stations list and on their card.
- **New:** a digipeater's card and its row in the Stations list say Fill-in or Wide, from its beacon and what it repeats.
- **New:** choosing Wide for a radio's digipeater asks first whether the station has the range for it.
- **Changed:** Feedback in the top bar is a button with the word.
- **Changed:** on Linux the AppImage's update shows as one step: the window restarts once.
- **Changed:** the tray menu and its notices speak your system's language, one of the page's nine.
- **Changed:** each radio acks a limited number of messages a minute, an HF or LoRa radio far fewer; stations you wrote to come first.
- **Fixed:** a frame damaged on its way from the radio is counted, not taken for a packet; the log says when Bluetooth gets no answer.
- **Fixed:** HF tests: with a tall chat, Past tests opens whole above it; the chat is shorter while they are open.
- **Fixed:** a radio keyed by RTS or DTR of its CAT port is no longer keyed for a moment when its radio control starts (Linux).
- **Fixed:** a clock set far ahead no longer deletes the stored packets, weather and stations, and one set back no longer delays beacons or retries.
- **Fixed:** on Windows an update keeps the start at sign-in as it was, and the AISStream ships layer connects on a new installation.
- **Fixed:** in a container, wrong access keys from one device no longer shut every device out; the support file names no network address.

## 0.32.0

- **New:** radio control (CAT): choose your radio's model from Hamlib's list, or your own rigctld or flrig; Test asks the radio.
- **New:** the radio's mark in the top bar shows its frequency and chooses one; it follows the dial and warns of a wrong mode.
- **New:** a radio can be keyed by its control, or by RTS or DTR of its CAT port.
- **Changed:** PSK Reporter gets the exact frequency the radio was on when it heard each station.
- **Changed:** the status report says each radio's own frequency; the Status group's rigctld field is gone.
- **Changed:** a radio keyed through flrig or rigctld now has it as its Radio control, keyed by the control.
- **Changed:** shorter radio type names, such as *TM-D710, TH-D72* and *Device on Wi-Fi*.
- **Changed:** the update check no longer brings an HF frequency: the suggested frequencies are the project's list.
- **Changed:** on a phone the map's sheet holds several cards, and the Radios mark, long labels and the HF tests chat fit.
- **Changed:** the feedback button in the top bar is larger, and Settings, Help has it again.
- **Changed:** HF tests: Past tests sits just above the chat.
- **Changed:** HF tests: the chat has a visible handle to drag it taller or shorter.
- **Fixed:** on Linux `neoaprs doctor` knows the app's own start at sign-in and no longer calls the service missing.

## 0.31.1

- **New:** a Docker image for a Linux server, a NAS or a Raspberry Pi: `ghcr.io/oh2gba/neoaprs`.
- **New:** `neoaprs doctor` warns when a radio is keyed on the CP2105's Enhanced COM Port (a Yaesu's CAT port) and names its Standard COM Port.
- **New:** a Repeating tab, out of Settings: each radio's digipeater, the gateways between your radios, and a list of what was repeated or passed.
- **New:** each radio's digipeater is a choice: Disabled, Fill-in (WIDE1-1 and your call) or Wide (WIDEn-N too), on Mercury radios as well.
- **New:** a gateway between two radios is made with two choices and Add; it passes only a packet whose path names its call.
- **New:** the digipeater and the gateways no longer send on a station's every beacon: positions, weather and status at most every few minutes.
- **New:** the Repeating list says why a packet was not sent on, and opens as a card from the map's right-click menu.
- **New:** a waiting message says why it waits (behind another message, a busy channel, the radio transmitting) and can be sent now without cancelling it.
- **New:** Packets: Save writes the list as shown, with its filter, to a text file.
- **New:** Settings, Help: Check this computer shows what `neoaprs doctor` finds, in a window you can copy from.
- **New:** the + in Messages asks for the call and the radio; for a station already heard the radio is filled in.
- **New:** HF tests: drag the chat taller or shorter on a desktop, and it stays so; on a phone it fills the room.
- **New:** HF tests: typing @ in the chat offers the calls seen in it, and the chat's head shows whether it is connected.
- **New:** times on the page are in your local time, or in UTC with Use UTC in Settings; the HF tests follow it.
- **Changed:** Stations: a station heard that has sent no position says "no position", in the list and on its card.
- **Changed:** Send feedback / logs is the speech bubble in the top bar; its window says the reference and stays open until you close it.
- **Changed:** on a busy Mercury channel your frames wait less: a frame's length at least, 12 s at most.
- **Changed:** the log says why a Bluetooth or serial line was lost, and how a Bluetooth radio's channel was found.
- **Changed:** NeoAPRS brings its own font, Atkinson Hyperlegible, so the page looks the same on every system; Japanese text uses your system's font.
- **Fixed:** on Linux a radio keyed by RTS or DTR is no longer keyed for a moment when its modem starts.
- **Fixed:** a modem whose sound card another program holds waits until the card is free and says so, instead of being started again and again.
- **Fixed:** a message goes on the radio that heard the station itself, not on one that heard only a copy through an iGate.
- **Fixed:** `neoaprs doctor` and `neoaprs service status` say whether the service is enabled and what it starts.
- **Fixed:** HF tests: in the chat, emoji made of several, such as a family or a flag, arrive whole.
- **Fixed:** a radio on a Bluetooth COM port is no longer given up while its data still arrives, nor while the channel is quiet.
- **Fixed:** a Bluetooth radio whose serial port is busy is no longer connected to its hands-free service instead.

## 0.30.0

- **Fixed:** HF tests: the chat shows the newest line after a visit to another tab, and the line you send.
- **Fixed:** HF tests: Join joins a test at once again.
- **Fixed:** in the Linux window on KDE, text is in your desktop's font again, no longer in a heavier one.
- **Fixed:** on Linux the window opens also where the tray icon cannot be shown.
- **Fixed:** an answer across a pair of radios goes back through the digipeaters the message came by, not just one hop.
- **New:** a message's Route can have a path on a Mercury radio too, for a station behind another station's pair.

## 0.29.0

- **Changed:** the Linux and Mac window is the system's own web view: the AppImage is 50 MB, was 165; the Mac app 41 MB.
- **Changed:** on a desktop without WebKitGTK, such as KDE, NeoAPRS opens in the browser until its packages are installed; `neoaprs doctor` names them.
- **Changed:** the Linux window needs WebKitGTK 2.40 or newer, which Ubuntu 22.04 has with its updates.
- **Changed:** on Linux and the Mac the window starts once with the page's own choices fresh: language, panels and map view.
- **Changed:** on Linux a click on the tray icon opens its menu.
- **Changed:** in the Linux window a right-click in a text field shows no menu: cut, copy and paste are on the keys.
- **Changed:** Download logs gives the name of the file it made.
- **New:** the AppImage puts NeoAPRS into the desktop's menu, which also gives the window its icon.
- **New:** `neoaprs doctor` says whether the AppImage's window and tray icon can show, and which package gives each.
- **New:** started with no display, as in an SSH session, the app prints the page's address.
- **New:** with neither a window nor a tray icon, the log and `doctor` say so, and starting NeoAPRS again opens the page.
- **Fixed:** in the Linux and Mac window, Download certificate and Download logs save where you choose; Linux asks before replacing a file.
- **Fixed:** on Windows a radio's frequency and mode are read from a rigctld named `localhost`.
- **Fixed:** on Linux the app no longer closes by itself a few seconds after Update now.

## 0.28.0

- **New:** on Linux a radio's sound can be a PipeWire or PulseAudio device, apart for receive and transmit, where ALSA's plug-in for it is installed.
- **New:** one channel of a multichannel sound device can be chosen for receive, so nothing else on it is mixed in.
- **New:** a + in Messages opens a conversation with a station you have not heard yet; its Route sets the radio and the path.
- **New:** Settings, Internet (APRS-IS) has a third tick, Show Internet packets heard by radio; a message to you is always shown.
- **New:** a Sound card radio can be keyed through flrig or rigctld, sharing the radio's CAT port with your other programs.
- **New:** `neoaprs doctor` says whether the flrig or rigctld a radio is keyed through answers.
- **New:** Windows: virtual COM ports (com0com, VSPE and the like) are listed by name in the Port lists; only COM names are taken.
- **New:** with Send what I hear on, messages to ANSRVR, OTA and EMAIL-2 go over the Internet, and their answers come back the same way.
- **New:** past HF tests can be deleted from your own list with the bin; other stations still see them.
- **Changed:** the Monitor card's waterfall fills the card however tall it is made, up to ten minutes back, at once.
- **Changed:** Radio only can be ticked for a station on Mercury; Ask around and Local info on Mercury go Radio only too.
- **Changed:** the ack to a message sent Radio only goes Radio only too.
- **Changed:** RF only is called Radio only, in each language's own word.
- **Changed:** two radios can take two channels of one multichannel sound card.
- **Changed:** behind a reverse proxy: allow it with `neoaprs db set web/proxy true`, see the manual's network page.
- **Changed:** a new secure connection's certificate is good for your station's own names only; `neoaprs doctor` names one it leaves out.
- **Changed:** NeoAPRS looks for a new version every six hours.
- **Changed:** three radio types have shorter names.
- **Changed:** HF tests: Plan a test opens in a window, from a button at the top of the tab.
- **Changed:** HF tests: Past tests fold away, closed at first.
- **Changed:** the HF test board takes at most five planned tests per call.
- **Changed:** on a phone a satellite's card opens with its frequencies, mode and path, the map above it.
- **Fixed:** odd or damaged packets, GPS sentences and modem lines no longer stop a packet or a list from being read.
- **Fixed:** a sound device that is gone reads Not found, and the sound fields keep their place.
- **Fixed:** a Bluetooth radio whose COM port another program holds says so, and one switched off is told in five seconds.
- **Fixed:** HF tests: the time until a test stays on one line.
- **Fixed:** the HF tests chat shows offline when the network answers with something else, such as a hotel's login page.
- **Fixed:** a satellite's card shows the frequencies that are confirmed: today the ISS and SONATE-2.
- **Fixed:** no footprint line is drawn across the map where a satellite's footprint crosses the date line.
- **Fixed:** on a phone the header's marks show whole before the call is set, and the HF tests tab is one scrolling column.
- **Fixed:** a field with a wrong value keeps its red mark while you are in it.
- **Fixed:** the Monitor card's waterfall catches up on a slow device instead of losing what it missed.

## 0.27.0

- **New:** on Windows a paired Bluetooth radio is listed by its name and connected to directly.
- **New:** the HF tests tab has a chat: a line to everyone using the tab, over the Internet, never on the air.
- **New:** a new line in the chat tells you as a message does; Notifications has HF tests chat to switch it off.
- **New:** the Internet box lists the packets that Send what I hear put on APRS-IS.
- **New:** a radio type under Mercury, Your own program, for a Mercury you run yourself.
- **Changed:** a Mercury radio sends nothing through a Mercury it did not start and says another program is using the modem's ports.
- **Changed:** a Mercury radio whose modem is not running sends nothing and no longer shows connected.
- **Changed:** a Mercury radio whose keying port another program holds, or that is not there, says so at once and tries again.
- **Changed:** the support file counts every time Mercury heard nothing and lists how its last ten starts ended.
- **Changed:** a port that cannot be opened says why: the device does not answer, is not paired or refused, or another program holds it.
- **Changed:** a KISS radio that receives text instead of KISS says so in its status line.
- **Fixed:** an error of the page itself is written to the log again, and never shows "That did not work".
- **Fixed:** the Internet box names the APRS-IS server without its port.
- **Fixed:** Ask around shows its whole question in every language.
- **Fixed:** a Mercury radio no longer stays busy for ever on a noisy band.
- **Fixed:** on a phone the settings' lists and Feedback / send logs show their whole words, and choosing an aircraft source moves nothing below it.

## 0.26.1

- **Changed:** Mercury 1.9.26, Rhizomatica's newest, is the HF modem NeoAPRS carries.
- **Changed:** Updated the libraries and the bundled Python.

## 0.26.0

- **New:** a Satellites layer on the map: the ISS and the APRS satellites, with the next pass and the Doppler.
- **New:** each open satellite card draws its footprint and its track ahead on the map.
- **New:** Settings, Internet (APRS-IS) has two ticks: Show Internet stations, and Send what I hear.
- **New:** Send what I hear makes your station an iGate for its radios, with no passcode to type.
- **New:** ships from AISStream anywhere, with a free key of your own and a Get a key link beside its field.
- **Changed:** aircraft glide on the map between their reports instead of jumping, and ships that report course and speed too.
- **Changed:** aircraft are drawn in the yellow of the flight-tracking maps.
- **Changed:** choosing a source for aircraft or ships switches that layer on in the browser you chose it in.
- **Changed:** HF tests are always shown, with or without an HF radio.
- **Changed:** a station that gated with a passcode set by hand goes on gating.
- **Fixed:** an open aircraft or ship card and the trails stay when you come back to the page from another tab or program.
- **Fixed:** Esc closes one card or window at a time, the newest first.
- **Fixed:** `neoaprs db list` and `get` show a passcode or a service's key only by its length.

## 0.25.0

- **New:** classic APRS on HF at 300 baud with a sound card: the radio type Sound card, 300 (HF).
- **New:** a KISS TNC or your own Direwolf on HF has an On HF tick: it then sends as sparingly as Mercury.
- **New:** Services in the Messages tab start a message to APRS Thursday, an ANSRVR group or APRS OTA for you.
- **Changed:** the kind of radio that was called FM is called Packet, beside Mercury and LoRa.
- **Changed:** Add radio lists the types in groups: Packet, Mercury, LoRa and Without a radio.
- **Changed:** a message you have not sent yet stays in its own conversation when you open another.
- **Fixed:** on a Mac, a NeoAPRS service that refuses to start stays stopped, and `neoaprs service status` says why.

## 0.24.2

- **New:** HF tests that are over stay listed as past tests, in the app and on the website.
- **New:** each pair of radios has an (i) that shows, with a picture, how a packet is passed between them.
- **New:** PSK Reporter has a box of its own in a Mercury radio's settings.
- **Changed:** the suggested Mercury frequencies open from one row in the radio's box.
- **Changed:** Ask around and Local info have no RF only tick; both are sent RF only, as before.
- **Changed:** Send logs says that the e-mail address is optional and that you can write in any language.

## 0.24.1

- **Fixed:** a tune tone or keying test on a Mercury radio can always be stopped.
- **Fixed:** a radio that is switched off stays off.
- **Fixed:** a Mercury radio whose sound card is lost while running shows it and recovers by itself.
- **Fixed:** a Mercury radio that hears nothing says so until it is restarted.
- **Fixed:** on Windows no modem keeps running after NeoAPRS ends, and stopping a Mercury radio lets it unkey first.
- **Fixed:** the app can always be quit from the tray, also while its window is still starting.
- **Fixed:** a setting is shown as saved only when your own save went through.
- **Fixed:** an update no longer stays on "downloading" or "installing" after an error.
- **Fixed:** a beacon's or a radio's problem line goes when its cause is gone.
- **Fixed:** alert commands on Windows keep accented letters.
- **Changed:** a weather station repeating the same values within a minute is stored once, and the database gives room back.
- **Changed:** the log names each radio the same way throughout.
- **Changed:** error texts of settings no longer name ports or paths.

## 0.24.0

- **New:** a Mercury radio can report the stations it hears to PSK Reporter, where they show on the map under the mode NEOAPRS.

## 0.23.4

- **New:** 10 m among the suggested Mercury frequencies: 28.1800 MHz USB.
- **New:** Send logs takes an e-mail address for a reply, if you give one.
- **Fixed:** on Windows the computer's incoming Bluetooth port is no longer offered as a radio's port.
- **Fixed:** a radio whose port takes no data is no longer shown as connected.
- **Fixed:** the ships layer says when its receiver sends no AIS.
- **Fixed:** a Mercury modem that stops receiving is restarted.
- **Changed:** HF tests: the dial is typed as a number only; MHz and USB are fixed.
- Thanks to EA8EE, whose reports led to these fixes and to the 10 m frequency and the e-mail field.

## 0.23.3

- **Fixed:** the ALOHA circle is drawn: it reaches the farthest station heard while the channel is not full.

## 0.23.2

- **New:** day and night on the map for every station.
- **Changed:** the marks at the top right are larger.
- **Changed:** a single radio's mark at the top right shows the radio's name.
- **Changed:** Settings, Map: Aircraft and Ships each have a box of their own.

## 0.23.1

- **New:** RX only is switched at the top right of the page, on every tab. The tick in Settings is gone.

## 0.23.0

- **New:** a bulletin has a Sent for list: 1 to 12 hours, an announcement 1 to 7 days.
- **New:** a bulletin takes the next free number or letter by itself.
- **New:** non-metric units: Settings.
- **New:** day and night on the map, for a station with an HF radio.
- **Changed:** everything sent by the clock waits a random moment first.
- **Changed:** Mercury is updated to 1.9.25.
- **Changed:** encrypted messages are no longer in the downloads.
- **Changed:** place names on the map follow the page's language.
- **Fixed:** several issues.

## 0.22.0

Two of your radios can pass packets to each other, when a station asks for it.

- **New:** two of your radios can pass a packet from one to the other when its path names the pair's call: Settings, Digipeater.
- **New:** a message or an ack to a station heard on HF through such a pair goes back the same way.
- **Changed:** on a Mercury radio a station's Route says which station it is answered through.
- **Changed:** in Settings, Map, Aircraft and Ships stand in a box named Layers.

## 0.21.2

An aircraft's card says more, and aircraft are larger on the map.

- **New:** the card of an aircraft from a Radarcape says where it comes from and where it goes: From Stockholm (ESSA), To Helsinki (EFHK).
- **New:** an aircraft's card shows its vertical speed.
- **Changed:** aircraft are drawn larger on the map.
- **Changed:** in Settings, Map your own aircraft receiver is called My own receiver, as for ships.
- **Changed:** the card of a Radarcape's aircraft names Radarcape as its source.

## 0.21.1

Aircraft from a Radarcape, drawn by their kind and with a track, and cards on the map that can be resized.

- **New:** aircraft on the map can come from your own Radarcape: choose Radarcape in Settings, Map and type its address.
- **New:** an aircraft is drawn by its kind: airliner, light aircraft, helicopter, glider, balloon or drone.
- **New:** the track of the aircraft or ship whose card is open is drawn on the map.
- **New:** the Packets and Monitor cards on the map can be resized, and remember their size.
- **Changed:** in Settings, Map the receiver that reads tar1090 or dump1090 is named so.
- **Changed:** a Sound card radio holds its key 200 ms after a packet, so a slow sound card on Windows cannot cut the packet's end.
- **Fixed:** a radio's box in Settings no longer moves its levels and buttons while the radio receives.

## 0.21.0

Layers on the map: a locator grid, and aircraft and ships from your own receiver or the internet.

- **New:** the map has a Layers button: Tracks, the ALOHA circle and a locator grid, each with its tick.
- **New:** aircraft on the map, from your own ADS-B receiver, adsb.fi or adsb.lol: choose the source in Settings, Map.
- **New:** ships on the map, from your own AIS receiver or, in Finnish waters, Fintraffic.
- **New:** a click on an aircraft or a ship opens its card on the map; they are never in the tabs.
- **New:** the map's menu has Packets: the Packets tab as a card over the map.
- **New:** the Statistics card shows each radio, what you sent, copies, the five busiest stations and the busiest hours.
- **New:** each field of Post a bulletin has an (i), with a picture of how a group bulletin works.
- **Changed:** Settings has one notification group in the app, and says notification and sound throughout.
- **Changed:** the map's Radius is at most 300 km; a larger one becomes 300 and the map already downloaded stays.
- **Changed:** the tray's Open in browser shows only while Allow access from the network is on.
- **Changed:** About sends ideas and bug reports to the Send feedback / logs button; the project's address is neo@oh2gba.eu.

## 0.20.4

The sound card's sliders look as they should, and a handful of open ends are closed.

- **Changed:** the sound card's two sliders are the same length, each shows its percent, and they look like the rest of the page.
- **Fixed:** a Sound card or Mercury radio no longer says in its Terminal that it is waiting and trying again each time it starts.
- **Fixed:** on Windows, an installer run by hand over a running NeoAPRS no longer gives up halfway.
- **Fixed:** the app of an AppImage run unpacked no longer loses its files when its NeoAPRS stops before it.
- **Fixed:** on Windows, `neoaprs gps-replay` ends at Ctrl+Break.

## 0.20.3

Sliders for the sound card's levels, a receive level that follows the audio at once, and no radio sending through another's modem.

- **New:** a Sound card or Mercury radio has sliders for the sound card's own transmit and receive levels, where the card has them.
- **New:** NeoAPRS puts the sound card's levels back each time the radio starts, so a replug no longer leaves the radio faint.
- **Changed:** a Sound card radio's Receive level follows the audio ten times a second while you look at it.
- **Changed:** on Linux, a Sound card or Mercury radio's Keying list starts with the serial ports on the radio's own USB hub.
- **Changed:** a radio whose Transmit level you moved off 0 dB keeps its - and + in place of the sound card's slider.
- **Changed:** a Sound card radio stops listening once when you stop pressing the Transmit level's - and +, no longer once for each press.
- **Changed:** a right-click in the app's window no longer shows a menu with Back and Reload; text fields keep cut, copy and paste.
- **Fixed:** after Update now of an AppImage the app's window and tray start again as the new version; Stop and quit still stops NeoAPRS.
- **Fixed:** the app of an AppImage run unpacked, on a computer where it cannot be mounted, did not start NeoAPRS.
- **Fixed:** the update window no longer moves when Update now is pressed, nor while it downloads, installs or fails.
- **Fixed:** a Sound card radio did not start when the data folder's path was long.
- **Fixed:** Ask around no longer says "by (default)" when the radios it went on have different paths; the line names no path then.
- **Fixed:** in the Email tab the list of radios beside Check email has its label, Send on.
- **Fixed:** a radio whose modem cannot start, its program missing or its sound card in use, no longer sends through another radio's modem.

## 0.20.2

All radios are equal: each thing goes on the radios you tick; the Sound card radio and Update now put right.

- **New:** with several radios, Ask around and Local info have their own Send on and send one request on each radio ticked.
- **New:** with several radios, **Post a bulletin** has its own Send on, and a bulletin of yours on the board shows its radios.
- **New:** with several radios, the Email tab has a list to choose the radio email goes on: any radio that can send, Mercury too.
- **New:** each FM radio has its own ALOHA circle on the map, from the stations it heard.
- **Changed:** no main radio: all radios are equal. The update ticks everything for the old main radio and puts its box first.
- **Changed:** with several radios, a thing ticked for no radio that is on is not sent, the beacon too; nothing falls to another radio.
- **Changed:** a radio added or switched on no longer moves the status, bulletins, Ask around, Local info or email off their radios.
- **Changed:** with several radios, a new object is ticked as the object you saved last, and a new bulletin as the one you posted last.
- **Changed:** bulletins and the status repeat no more often than every 30 minutes on Mercury and LoRa radios.
- **Changed:** a station whose only radio that sends is a Mercury radio can send email; Send was off there.
- **Changed:** in Local info a station that answers shows the radio it answered on, and its categories and Ask again go on that radio.
- **Fixed:** a Sound card radio opened the line to its modem three times a second, for ever; it now keeps it open.
- **Fixed:** a Sound card radio's Receive level never changed; it now follows the audio and is empty with the radio off.
- **Fixed:** a sound card or a port stayed greyed out for other radios after its radio changed type, was switched off or removed.
- **Fixed:** after Update now the page comes back on the port it was on; the app's window follows NeoAPRS if it must take another.
- **Fixed:** after Update now an AppImage that ran mounted is mounted again, no longer unpacked into the temporary folder.
- **Fixed:** the update window has lost its closing sentence about settings and open pages, and its restart line is short.
- **Fixed:** the Path fields show the path that radio really uses: a LoRa radio's Recommended is WIDE1-1, no longer the station's WIDE2-2.

## 0.20.1

Simpler names for the radio types, a Send on for the status text, and small things put right after 0.20.0.

- **New:** 80 m among the suggested HF frequencies: 3.5850 MHz USB.
- **New:** with several radios, the status text has its own Send on, as the beacon has.
- **Changed:** simpler names for the radio types: Sound card instead of Sound card (Direwolf), and the list says what you have, not what runs inside.
- **Changed:** **Add radio** lists the radio types in groups: FM, Mercury, LoRa, and Without a radio.
- **Changed:** a radio on the Mercury modem is called Mercury, no longer HF, on its tags and its box: the modem works on any band.
- **Changed:** a packet and a station name the radio that heard them (FM, Mercury, LoRa or the name you gave it), no longer RF.
- **Changed:** the status text and the beacon comment show how many characters are left, as a message does, and no text takes more than fits.
- **Changed:** in **Post a bulletin** each kind says what it does: sent for 4 hours, sent for 3 days, to one group.
- **Changed:** Send feedback shows its log file by name: download it to look inside, or remove it to send your message alone.
- **Changed:** the (i) buttons show nothing on hover.
- **Changed:** in Dutch a radio is "radio", no longer "set".
- **Fixed:** in the app's own window, Settings → Notifications named the NeoAPRS computer and this browser; it now says this computer and this window.
- **Fixed:** in the eight other languages some reasons, status lines and labels were still in English.

## 0.20.0

As many radios as you have, FM, HF and LoRa side by side, a new look, HF tests and the page in Dutch.

- **New:** as many radios as you have, of any type: add, name and remove them in Settings → Radio, and choose the main radio.
- **New:** with several radios, Send on chooses the radios of the beacon and of each object; Ask around and Local info choose theirs.
- **New:** LoRa APRS boards are radios: an iGate on the network, or a board on USB or Bluetooth, with each packet's signal where given.
- **New:** radios on Bluetooth LE work from the downloads.
- **New:** the radio type Sound card (Direwolf): on Windows and Linux, a Digirig, AIOC or USB sound card needs nothing else installed.
- **New:** a Yaesu FTM or a TNC without KISS can be a receive-only radio: what it hears is on the map, and nothing is sent.
- **New:** the **HF tests** tab, with an HF radio on: plan a test on the air, and see when and on which frequency others test.
- **New:** **Monitor** in the map's menu shows a sharper HF waterfall with a frequency ruler; a right-click sets how fast it scrolls.
- **New:** a heard message, packet and station show the signal the radio measured (SNR), and a station's card graphs it.
- **New:** the page speaks Nederlands, its ninth language.
- **New:** **Open on a phone** in Settings → Web page, in place of the addresses: a phone's camera reads the code and opens the page.
- **New:** `neoaprs db radios` lists the radios, `neoaprs db set radio/1/port ...` sets one of their settings, and `neoaprs doctor` names each radio.
- **New:** a new installation starts with no radio; `neoaprs db radios add TYPE` adds one from the command line.
- **New:** `neoaprs db restore` puts back the copy of your data that an update keeps, to go back to the release before.
- **New:** Update now installs a release only when its list of checksums carries the project's signature.
- **New:** the Terminal shows the Dummy radios' made-up traffic too.
- **Changed:** a new look: the page takes the colours and shapes of the project's site, light and dark, and the icon is petrol and mint.
- **Changed:** a conversation shows the radio its messages go on; the FM and HF buttons beside Send moved into Route.
- **Changed:** a message goes on the radio that heard the station within six hours, FM or LoRa before HF, and keeps it for retries.
- **Changed:** an FM beacon under 30 minutes is no longer slowed to 30 while an HF radio is on; HF and LoRa beacons wait 30.
- **Changed:** the status report goes out at every status interval while the beacon is on, changed or not.
- **Changed:** the recommended path of a fixed station is WIDE2-2.
- **Changed:** Post, Ask, Ask around, a station's questions, Beacon now, Send status now, Retry and Send my key wait for their radio, as Send does.
- **Changed:** Find my radio shows only for a radio on a serial port, skips the GPS port, and no longer stops the other radios.
- **Changed:** the setup guide's Radio step saves each change at once, as Settings does, and can add any radio.
- **Changed:** a port, sound card or keying line that another radio or the GPS receiver uses is greyed with its user and refused.
- **Changed:** the app's window opens at once while NeoAPRS starts; on Windows a small loading window comes first.
- **Changed:** the HF modem is Mercury 1.9.24.
- **Changed:** the detailed map no longer downloads a helper program first.
- **Changed:** the connection mark at the top says NeoAPRS, not Server.
- **Changed:** texts that mean any radio say radio, not TNC, and more of the page is translated in every language.
- **Changed:** an object on an HF or LoRa radio repeats at most every 30 minutes once its first sends are out.
- **Changed:** the alert's distance tickbox is greyed while there is no position; two lines of explanation are gone.
- **Changed:** a radio of a type this version does not have, from a newer NeoAPRS, is left off and the station starts.
- **Changed:** smaller downloads: the Mac app by 200 MB, the Windows installer by 13 MB, the AppImage by 10 MB; Windows uses 60 MB less.
- **Fixed:** a page on another device could change the alert command, the update address and the map source. Only this computer can now.
- **Fixed:** behind a reverse proxy, visitors were taken for the NeoAPRS computer itself. They are now asked for the access key.
- **Fixed:** a message too long for its radio waited for ever. It now fails at once and says it is too long for the radio.
- **Fixed:** the support summary showed an old error as the present problem.
- **Fixed:** the HF radio's status lost the reason the modem had stopped at its next try. It now keeps it until the modem runs again.
- **Fixed:** while a database was being brought up to date, the app gave up after a minute and a second start stopped. Both now wait.
- **Fixed:** an update interrupted again and again (a power cut) could fill the disk. NeoAPRS now keeps one copy of your data from before it.
- **Fixed:** a burst of questions could make NeoAPRS send a flood of answers. It now sends at most ten frames of answers a minute.
- **Fixed:** an object sent on HF alone repeated at the slow rate of its VHF path.
- **Fixed:** the ALOHA circle on the map counted the stations heard over HF too. It now counts only those the FM radio hears.
- **Fixed:** a message with `&`, `<` or `>` came out garbled in the Linux alert notification.
- **Fixed:** with network access off, the page opened on a Raspberry Pi by its own name could not connect.
- **Fixed:** a click on a tab could move the whole page a little to the left.
- **Fixed:** in the Windows app's window, "Download certificate" and "Download logs" did nothing; they save the file now.
- **Fixed:** a program of yours with Mercury in its name could be ended as a Mercury NeoAPRS left running; now only its own is.
- **Fixed:** a device logged in over plain http could open the page over https. It now logs in once more.
- **Fixed:** a message not sent for want of the connection to NeoAPRS said so in English in every language.
- **Fixed:** the HF radio, choosing its keying by itself, could key on a port another radio or the GPS receiver uses. It no longer does.

## 0.18.2

- **Fixed:** on a phone the page could show old messages after the phone had slept, until it was reloaded. It now catches up as soon as it is on the screen again, and whenever it has heard nothing from NeoAPRS for half a minute.
- **Fixed:** with the HF radio alone, the log said "the beacon is due and the TNC is not connected" at every beacon time, about the FM radio that was switched off. The HF beacon went out all along; the FM one now rests while its radio is off.

## 0.18.1

- **Fixed:** Windows Defender could take NeoAPRS for a trojan and remove it, usually right after an update: NeoAPRS then vanished, or stopped without a word. The programs now say what they are, are built in a way that no other program shares, and the message alert no longer runs PowerShell in the way malware does.
- **Fixed:** on Windows, Update now brought NeoAPRS back without encrypted messages when it ran with `--encryption`, and the start at sign-in lost the option. Both keep it now, and so does an update installed by hand.

## 0.18.0

- **New:** the **Spectrum** in the HF radio's box is a waterfall: the radio's audio from 300 to 2700 Hz scrolls down from the top, the last twelve seconds or so in view, so that a station's carrier shows as a line and a frame as a block in the marked band where frames sit. It is drawn in the colours of a rig's waterfall, from dark blue through cyan and yellow to red as a signal gets stronger, your own transmissions too. The receive level bar under it is as it was.
- **Fixed:** on Windows, an HF sound card that Mercury could not open was said only when Mercury ended, which could be many minutes later, and the HF radio showed connected until then. Now it is said at once, as on Linux.
- **Fixed:** the desktop app no longer leaves a warning about a missing icon in the log at every start.
- **Fixed:** after a change of the HF radio's settings our frames could wait up to 20 seconds and the HF box said the channel was busy: what the modem said of the channel before the change still held the radio after it.
- **Fixed:** on Windows a radio whose speaker and microphone carry different numbers ("Speakers (2- USB Audio CODEC)" beside "Microphone (USB Audio CODEC)", as after moving the radio to another USB port) was offered as two separate devices, and NeoAPRS proposed the computer's own headphones and microphone for the HF radio. The two are one card again, named after the radio.
- **Fixed:** with the spectrum scope open, the HF radio's pictures could come twice as often as they should, or go on being made for a page that had already been closed.
- **Fixed:** a station you forgot got its old radio for messages back after a restart, although it was messaged on FM again meanwhile. Forgetting a station, or every station, now forgets its radio too.
- **Fixed:** Send feedback / logs and Download logs failed with "The file could not be made (error 500)" on a computer whose sound card names the system could not read; the HF radio did not start there either. Both work now.
- **Fixed:** a note to Send feedback / logs with half of an emoji in it (some programs paste one) was not sent, and the Help group said there was no internet connection.
- **Fixed:** the words written in Send feedback / logs were gone when the send failed; they are there again when you open it, until a send works.

## 0.17.4

- **Changed:** 6 m, 50.620 MHz USB, is among the suggested frequencies, where the first test on the air ran; the HF box keeps room for its three lines.
- **Changed:** Send logs in the Help group is now **Send feedback / logs**, the one button of the group: the same note and logs, for a problem or for any feedback, and the window shows the logs file it sends attached. Download logs moved to the last line of About.
- **Changed:** About names the version of the Mercury modem built in.
- **Changed:** the .deb packages are also in each release as `neoaprs_arm64.deb` and `neoaprs_amd64.deb`, so the project page downloads the one for a Raspberry Pi or a PC at once.

## 0.17.3

- **New:** while both radios are on, FM and HF stand before Send in a conversation: the one the messages to that station go over is pressed, and pressing the other sends them over it from then on, also the retries of a message on its way. NeoAPRS keeps the choice for the station across a restart. Before, a station heard on both radios was always written to over FM.
- **New:** for exceptional circumstances only: the app takes `--encryption` and passes it to the NeoAPRS it starts and to Start at sign-in. Without it, nothing changes.
- **Changed:** a station whose position says it takes no messages can be written to. The conversation says the station may not take messages, with an (i) that says why; if nothing reads the message there, it gets no ack.
- **Fixed:** on Windows the tray icon's menu (Open, Start at sign-in, Quit and the rest) failed at every start.
- **Fixed:** the log says at the start whether encrypted messages are allowed, so that a support report shows it.
- **Fixed:** on HF two stations that sent at the same moment and collided retried at the same moments again, 32 and 64 seconds later to the second, and collided again. A retry on HF now waits a pause of its own of up to 20 seconds.
- **Fixed:** on Linux the HF radio could end up on another radio's sound card after a reboot or after plugging in a USB device: the setting kept the card's number, and Linux numbers the cards in the order it finds them. The Sound card field now keeps the card by its name, which does not change. A card chosen before is taken as the card that number means now; check that it is your radio's.

## 0.17.2

- **Fixed:** on Windows the HF radio's sound card could not be set right: Windows lists every sound card twice, as a speaker and as a microphone, and whichever of the two you chose was used to record and to play, so one of them always failed ("the sound card could not be opened"). The Sound card field now offers each card once, named after the card, and the modem records from its microphone and plays to its speaker. A card chosen before is taken as the whole card.
- **Fixed:** a support report names every sound card the HF modem sees, and the HF radio's settings and state, so that remote help can tell which one is the radio's.

## 0.17.1

- **New:** the FM radio and the HF radio boxes of the Radio group fold by the arrow in front of their names, as the groups do, and the page remembers in this browser which ones you folded. A box opens by itself when its radio is ticked and not connected, when the daemon refuses one of its settings, and when a mark in the header leads you to a setting in it.
- **New:** the HF radio's box has a **Transmit level** under Tune: the - and + beside it lower and raise the modem's audio to the radio in whole dB, the modem takes it at once, and the tuning tone follows it, so that you press Tune and watch the radio's ALC while you set the level. The peak of the latest transmission is shown beside it and turns red where the sound card clips.
- **New:** a small **Spectrum** under one row at the end of the HF radio's box (folded until you open it, and remembered in this browser): the spectrum of the radio's audio from 300 to 2700 Hz with the place of a frame marked, and the receive level as a bar with its good range, to set the radio's audio output by. It is only there while the modem can give it, and the modem makes it only while the fold is open.
- **Changed:** the HF radio's box shows **Suggested frequencies**, a line for each band (40 m and 20 m for now), from a small list on the project page that is looked at again whenever you open the box, at most every quarter of an hour, so that a move reaches every copy at once. The old row called Frequency looked as if the radio had said it; this says plainly that it is a suggestion.
- **Changed:** the HF radio no longer takes a step in the noise or a carrier beside the signal for another station: NeoAPRS reads the modem's spectrum and calls the channel busy when a signal as wide as a frame is on it, which it sees down to the weakest frames the modem decodes (the modem's own fixed threshold saw only frames from 6 dB up, and held the radio for up to 20 s at each rise of the band's noise). With a modem that cannot give the spectrum the old way is kept. There is nothing to set.
- **Fixed:** on Windows 10 and 11 "N" editions the HF radio's Mercury modem did not start: Windows stopped it with "ResampleDmo.DLL was not found", and the HF radio waited for it for ever. The modem no longer needs that file. An update also clears the Mercury folder of files older versions left there.

## 0.16.3

- **Fixed:** Update now, Send logs and the map download could fail on a fresh Windows with a certificate error where the browser of the same computer downloaded the same file (Windows fetches a missing root certificate only for a browser): NeoAPRS also trusts the usual list of root certificates (certifi), and a failed download no longer blames the internet connection.

## 0.16.2

- **Fixed:** on Windows the HF radio no longer depends on the Windows Firewall: NeoAPRS builds the Mercury modem itself, listening on this computer only, as on Linux and macOS, so there is no firewall rule, no prompt, no check and no **Fix** button; the VOX lead-in works on Windows too. (The check could fail for a user who is not an administrator, or on a computer whose security software answered "Access is denied", and the HF radio then never started. Thanks to OH2GAX for the logs.)
- **Fixed:** a copy installed with the install line before 0.16 could not update (the address its update window runs answered 404): every release again carries `install.sh` and the wheel it installs.

## 0.16.1

- **New:** **Send logs** in the Help group of the Settings tab sends the support file to the project with one press: a small window asks "What happened?", **Send** makes the same file as Download logs and sends it with your words, and the page says "Sent" with a short reference to quote (or why it could not be sent). Nothing is sent before you press Send. Download logs and the e-mail stay as they were.
- **Changed:** the HF radio's box shows the frequency the group meets on as the project page names it, through the daily update check, so that a move of the frequency needs no new release.
- **Fixed:** on Windows, a copy updated to 0.16.0 from an earlier version could miss the firewall rule Mercury needs; the HF radio's box now has a **Fix** button that adds it (Windows asks for permission once). The HF radio also starts without the installer's rule when the Windows Firewall already keeps the network from Mercury (on in every profile, inbound connections blocked by default, no rule that lets Mercury in), and the status line says plainly when the Firewall is off or a rule lets the network in.
- **New:** the groups of the Settings tab fold by the arrow in front of their names, and the page remembers in this browser which ones you folded. A group opens by itself when it has an error to show or when a mark in the header leads to a setting in it.
- **Changed:** a radio keyed by VOX no longer loses the start of a frame: the HF modem plays a short tone, 150 ms, just before each frame, so that the radio is transmitting by the time the modem's own signal begins (the Windows modem, which is Rhizomatica's own build, plays none). Other keyings are unchanged.

## 0.16.0

APRS over HF with the Mercury modem beside the FM radio, a macOS app, and encrypted messages for exceptional circumstances.

- **New:** APRS over HF with Rhizomatica's Mercury modem, as a second radio beside the FM one: the Radio group of the Settings tab has an **FM radio** box (the TNC of today) and an **HF radio** box, each with a tickbox. The modem comes inside NeoAPRS and asks only for the sound card and the keying (both picked for you); its stations appear on the same map and in the same Messages tab with an HF tag, messages to them are acked as on FM, there is no path on HF, the beacon goes at your interval with a floor of 30 minutes while HF is on, **Tune** and a keying **Test** help set the radio up, and a **Dummy HF radio** lets you hear the modem with no radio at all. Stations meet on 7.0541 MHz USB (40 m), which the HF box shows. See [docs/RADIOS.md](docs/RADIOS.md).
- **New:** a macOS app for a Mac with Apple silicon on macOS 14 or newer, `NeoAPRS-<version>-arm64.dmg`: drag NeoAPRS to Applications and open it once with a right-click, since it is not signed by Apple. Python, the window's web engine and the Mercury modem are inside, and nothing else is installed.
- **New:** encrypted messages between two stations, for unforeseen or exceptional circumstances: the daemon has to be started with `--encryption`, and without it none of this is there.
- **Changed:** the project page is <https://neo.oh2gba.eu/> (the header of the page links there), and the daily update check asks `https://neo.oh2gba.eu/version.php`; a copy installed before this one keeps asking the old address, which answers as before.
- **Changed:** the ways to install are the Windows installer, the AppImage, the .deb packages and the macOS app, which carry their own Python and the Mercury modem; the install line and the wheel are no longer offered (a copy installed that way keeps working as it is, and the update window sends it to the release page). The source tarball stays for packagers.
- **Changed:** the log says much more when something goes wrong with a radio, so that a support bundle is enough to help: the HF modem's program, sound card (and why that one), keying and ports, every frame sent and heard over HF with its size and signal-to-noise ratio, how long the channel was busy and the radio keyed, why a radio was restarted after a setting changed, each step of a message, and what Find my radio tried.
- **Changed:** the About part of the Settings tab names the HF modem, thanks everyone who tried NeoAPRS instead of three calls, and gives the year the project began (2026).
- The database is migrated from version 23 to 26 at the first start (a copy is made into `backup/` first, as always): what was kept so far is marked as heard or sent on the FM radio, the one there was. Nothing you have stored is lost.
- **Fixed:** the copy of the database that is made before a migration no longer piles up in `backup/`: the copies of the migrations before are removed once the new migration has gone through (a migration that fails leaves every copy), and a disk with too little room for the copy stops the migration before it starts.
- **Fixed:** the daily care of the database deleted the expired packets in one go, which on a busy Internet feed held up everything else the database was asked; it deletes a few thousand at a time now, the statistics graph is counted once a minute for all the pages, and on a Raspberry Pi's card the station rows are written once per station per half minute instead of once per packet heard. The packets that came from the internet are kept 2 days (the radio's 7): they were the bulk of the database.
- **Fixed:** an APRS-IS server that sent a line that is too long in its greeting or in the answer to the login made the Internet stations line say the Python library's own words; it says what happened now.
- **Fixed:** one station row that the page could not build (a view bug on one odd packet) stopped every topic after it from reaching the pages and filled the log with the same traceback every 100 ms; the item is left out and told once, and the other topics go on.
- **Fixed:** a message's retry could fall due late on a slow machine after the radio came back, because the time between the last tick that saw the radio away and the first that saw it back counted as time away.

## 0.15.0

The page in Finnish, and a map download that is kept when it is done.

- **New:** the page speaks Suomi. It is chosen like the other languages: the browser's language, or **Language** at the top of the Settings tab. The translation waits for native-speaking hams to read it: corrections are welcome.
- **Fixed:** a detailed map that had downloaded whole was thrown away, and the page showed the pmtiles program's own last line as the error ("did not say how big the extract is: Extract transferred 101 MB …"). The daemon looked for a line the program had written before the thousands of redraws of its progress bar, and had kept only the last two hundred lines. A download is complete without that line now, and the lines that say a size are kept apart (reported by Marko, OH2BEA).
- **Fixed:** what the map download says when it fails is for the operator: a server that could not be reached says so ("the map server could not be reached; is there a connection?") instead of the program's network error, and a failure of the daemon's own says that the log has the details instead of a Python exception name.
- **Fixed:** more texts that said nothing to the operator, after a review of every error the page can show. A server whose name cannot be looked up (the computer is offline) said "Unknown error -3" in the Internet stations line and the GPS line; it says that the name cannot be looked up and asks about the connection. A USB radio or GPS that is unplugged showed the serial library's own prose ("device reports readiness to read but returned no data…", on Windows "ClearCommError failed (PermissionError(13, …))"); it says that the device stopped answering. A refusal in the toast bar started with the command's protocol name ("send_message: …", "set_config: station/lat: …"); the reason stands alone now. A command that failed inside the daemon showed the Python exception's text; the page says in its own language that it did not work and where the logs are, and the log has the exception. A packet that could not be decoded said "malformed field (IndexError: string index out of range)"; it says the packet is damaged. The update check's "answer that is not a version" and the detail of a failed update (hover text with the library's error) are gone from the page.

## 0.14.5

A review of the whole program against the APRS specification and its own rules: bug fixes on the air, in the station book, in the radio's port handling and on the page, and a tidier code base; nothing new to set up.

- **Fixed:** a message sent or received after a whole conversation was deleted could show no unread count and raise no alert: the database gave it the number of a deleted message, which the page had already marked as read. A number is never given twice now, and the page starts over when the daemon's numbers are below what it remembers (a restored database).
- **Fixed:** after you changed the radio's COM port in the settings, NeoAPRS could still open the old radio's port when the new one was not plugged in (Windows, macOS): it followed the adapter it remembered. It remembers an adapter only for the port it was learnt for.
- **Fixed:** saving the settings while the radio's port was just opening could leave that port open until a restart (Windows, macOS). The adapter is now looked up after the port is handed over, and not at all for a TCP, Bluetooth or BLE port.
- **Fixed:** after the radio's line was lost, the radio status could keep an old problem ("the TNC sends text") instead of saying the loss; and the status flickered "connecting" every few minutes while the radio was silent.
- **Fixed:** a radio that was lost at the moment of a stop could be opened again after it; and a silent radio that was already in KISS could be sent "KISS ON" when its first bytes were the middle of a frame.
- **Fixed:** a GPS reached through a gpsd on another machine that vanished without closing the connection was never reconnected; it is asked again after a minute of silence. A GPS sentence with its end cut off is counted as damaged, not taken for a position.
- **Fixed:** a moving station answered `?APRS?` and `?IGATE?` with a footprint round the home it left, not round where it is. The answer to `?APRS?` no longer loses the position when the status text cannot be made.
- **Fixed:** the station table with Internet stations off showed the symbol and comment of a position that came from the internet, and lost from a station's track the radio positions heard before its first internet packet.
- **Fixed:** a station that beacons under the name of one of your objects changed the object's place and counts; the object is left alone.
- **Fixed:** an alert "within N km" stayed silent when a station's first known position was already near; it fires as "on the air" does for a first packet.
- **Fixed:** a setting changed with `neoaprs db set` while the daemon ran was overwritten by the next save from the page; a save writes only what it changes. `neoaprs db set` applies the same rules between settings as the page (a TCP profile with a serial port stored, a comment too long for the beacon), and `map/source` takes a path with a blank in it.
- **Fixed:** a failed automatic map download was marked done when an older map of another place existed; it stays wanted and is tried again. The map job and Update now could stay "busy" until a restart when a temporary file could not be deleted (Windows).
- **Fixed:** the beacon timer, the iGate's timer and the daily clean-up ended for good after one error; they log it and go on. A repeated ack could mark an older failed message with the same number as delivered after the numbers wrapped. A packet heard the moment the radio opened could be handled before messaging was ready; the radio is started last and stopped first, and one part that fails to stop no longer keeps the others from stopping.
- **Fixed:** `neoaprs open`, the desktop app and `doctor` said the page did not answer after a day or two of running: the daemon wrote the page's address once into a log that scrolls. It also keeps the address in a small file of the data folder now. On a computer with a proxy set in the environment they found no daemon either; they ask the daemon's page directly.
- **Fixed:** an alert command that holds the token of a chat or push service was written to the log and into the support bundle; its value is only "set, N characters" there now (so is a changed update address).
- **Fixed:** every warning of a daemon started by `neoaprs open` or the app was in `neoaprs.log` twice; it is there once, and what the daemon says before it has a log is in `launch.log`. `NEOAPRS_DEBUG=0` switched debug logging on; only `1` does. A data folder that cannot be used ended `run`, `open`, `app` and `db` in a traceback, and so did `neoaprs capture` with an output folder that did not exist, leaving the port open; they say one sentence. `neoaprs db set --data DIR KEY VALUE` was refused. A second Ctrl+C while the daemon is closing did nothing; it ends the process. The service installers told every user the page is on port 7303; they say the port of the settings. The update check could hang for ever on an unexpected error; it is asked again the next day.
- **Fixed:** a beacon comment that starts like `144/430 MHz` was read by every receiver as a course and a speed; it goes out with a blank before it.
- **Fixed:** a raw NMEA packet with an impossible course or speed made the daemon log an error and drop the frame; a telemetry value too large for a number put `Infinity` into the packet log. Both are packets that cannot be decoded now.
- **Fixed:** the route of a packet from the internet showed only the last digipeater when the line starred only that one; every digipeater before the star is shown. Regional aliases (`SS3-3`, `HOP7-7`, `FI2-2`) count their hops in the repeat schedule of an object and are shown as aliases in a route; an AX.25 address with a lower-case letter is read in capitals; an APRS-IS line whose path ends with an IPv6 address is read.
- **Fixed:** a Kenwood or Yaesu Mic-E packet ending with a carriage return showed no device or the wrong Kenwood model; damaged course/speed bytes of a compressed position showed a negative speed or 2565 km/h; `.../...` stayed in the comment; an object sent with the time `111111z` (permanent) showed the 11th at 11:11; an area object of type 6 was named "coloured line" and described to the right.
- **Fixed:** one wrong statement among the appends to the database lost the whole batch (up to 2000 packets) after three tries; only that one is dropped. The start read the whole packet table to find the last hour; it uses the index of the times.
- **Fixed:** iGates drawn with the R, T, 2 or L overlay (receive-only, transmit, LoRa) were not listed as iGates in Nearby or counted in the statistics; a group message left out stations with names such as WINLINK or OH2XYZ-L without a word; a station sitting still near the date line kept the room for a speed graph; the page asked for a topic again once for every update it missed; a pop-up blocked after the page loaded made an alert silent (the tab alerts now); 9.96 km read "10.0" and 359.6 degrees "360° N".
- **Fixed:** Esc on an open (i) note also closed the station cards, cleared the Objects form you were typing in and closed the setup guide; it closes the note only. The "More" tab menu opened with the mouse did not close on Esc; the keyboard could not press the trash can of an Objects row with Space; the symbol picker let Tab leave it; a long press on a station card's head opens the copy menu on a touch screen, and bubbles, bulletins and mails can be reached with the keyboard.
- **Fixed:** the trash cans, Forget all, Kill and New key changed width on the first press and moved their neighbours; they keep their width, and the sort arrow of the Stations table no longer shifts the columns. The station cards re-measured themselves on every packet heard from an open card.

## 0.14.0

- **A path builder.** A small button beside every path field (a station's Route, the beacon's path, Ask around, Local info's Ask, an object) opens a dialog that builds the path: the usual choices in one click, the digipeaters you hear direct and then those seen next to them in the routes heard, hop by hop, or a station's own route turned round (**As its packets come**). **Use** puts it in the field. It makes WIDEn-N plain: choose **Direct** or 1 to 3 hops and whether home digipeaters may take the first hop, see the path drawn hop by hop with who takes each, more than two hops marked and an impossible alias such as WIDE1-2 refused; its (i) is a short guide to WIDEn-N.
- NeoAPRS answers the general query `?IGATE?` while its iGate puts what the radio hears on APRS-IS (switched on, with a passcode, logged in and verified), as `?APRS?` is answered, with `<IGATE,MSG_CNT=0,LOC_CNT=n,UPL_CNT=n`: no messages to the radio, the stations heard direct in the last hour, and the packets put on APRS-IS since it started.

## 0.13.0

- **Replay on the map.** **Replay** in the map's menu (a right-click, or a long press on a touch screen) plays back how the stations moved over the last 1, 3, 6, 12 or 24 hours or 2, 3 or 7 days (all the daemon keeps; a span longer than the packets kept begins at the oldest): each station is drawn where it was, with its symbol, its call and its trail fading behind it, while the live markers and tracks give way. A bar at the bottom of the map has play and pause, a slider to go to any time of the span, the clock of the replay, the speed (60× to 3600×, a week in under three minutes) and the span, the two chosen while it is paused (greyed out while it plays, the same size); its cross or Esc closes it and the live map is back as it was. The positions come from the daemon's database (a new command, `position_history`), objects by their names and your own station by your call, thinned the more the longer the span (a week of a busy APRS-IS feed is well under a megabyte), keeping where a station waited before it drove off so that it waits there and then drives.
- **Alerts on a station.** **Alert me when…** in the station panel of the Stations tab tells you when that station comes on the air after half an hour of silence, comes within so many km of you, or is heard direct, any of them at once, once each time it happens. The daemon keeps and watches them, so they work with no page open: it runs the alert command as for a message (with a title of its own, `NEOAPRS_TITLE`, which the default command now shows; a stored old default is replaced by the new one, a command of your own is kept), and every open page chimes, shows a pop-up and says it in the toast with the time. A small bell after the call marks a station that has an alert.
- **Ask around.** The Nearby tab has a new first box that asks the stations in radio range to make themselves known: **Who is around** (`?APRS?`), **iGates** (`?IGATE?`) or **Weather stations** (`?WX?`), once, by radio. The answers arrive as ordinary packets on the map and in Stations; two quiet lines under Ask say what was asked, when and by what path, and how many stations that had been quiet for ten minutes spoke in the two minutes after. A new command, `general_query`, and a topic, `general`.
- **A path for a request.** Ask around and Local info's Ask have a closed **Advanced** fold with the **Path** the request goes by and **RF only**: a station that reaches the network only through a fill-in digipeater that relays it when it is named can ask by `OH2RDK-7,OH2RCH-2`, as its messages go. Left as they are, a request to QRU goes as before. The browser remembers them.
- **The packets of a station on its card.** A station's card has a graph of its packets heard in each of the last 24 hours, a bar for each hour, as the statistics card has for all the packets: under the facts, above Details, asked from the daemon when the card opens and every minute after (`packet_history` takes a call now). The graph keeps its room before the counts come, so the card does not grow. Your own station, objects and items have none.
- **The speed of a moving station on its card.** The card of a station that moves (its speed is above 0, or its track of the last day went more than 100 m) has a line graph of its speed along its track, under the packets graph: the same trip as the trail the map draws of it, from its oldest point to now (at least a quarter of an hour, at most a week). The speeds are read by the daemon from the station's positions (a new command, `speed_series`), asked for when the card opens and at each new position, and the graph keeps its room before they come. A fixed station's card has none.
- **One message to a station at a time.** A message you write to a station while your earlier one to it is still waiting for its ack is *queued*: it waits, quietly, with no attempt made, and goes as soon as the earlier one is acked, rejected, failed or cancelled. The station gets your messages in the order you wrote them and the channel is not filled with several at once. Messages to different stations, and those to the email gateway, bulletins and queries, do not wait. Cancel works on a queued message too.
- **What's new, after the update too.** The first time the page opens after an update, a quiet line says **Updated to NeoAPRS <version> · What's new**, and the link shows the release notes of every version since the one you had. **What's new** beside the version in Settings → Update check shows the notes of the version you run at any time.
- **A station panel in the Stations tab.** A click on a row (or Up, Down, Home and End) shows the station in a panel fixed at the bottom of the tab, as the box of the Bulletins and Email tabs is: Message, the questions, Show on map, Copy call, the QRZ page and Forget as buttons in plain view, a box for a question of your own (`?APRSH OH2GBA-15`, `?PING?`), **Ask for weather** (`?WX?`) for a weather station, the station's path and RF only, and the choices of Alert me when…, saved as they are changed. The list above keeps its place: the panel is half the tab whatever it shows, and its cross or Esc closes it.
- **A station's traffic.** The panel lists the station's packets and the messages you sent it, as the Packets tab lists packets, the latest 50, read from the daemon's log (a new command, `station_traffic`) and kept up as new ones come; a question you asked says **waiting…**, **answered** or **no answer** after two minutes. Packets from the internet are left out while Internet stations is off.
- The menu of a row of the Stations table is as short as the Packets tab's now, Copy call, Show on map and QRZ page, and the row's "..." button is gone: the rest is in the panel. The line under the distance of an alert and the note that many stations do not answer queries are gone too: a wrong distance has a red edge, and the traffic says whether a station answered.
- **The Beacon tab is now My station.** It holds your call and symbol, where your position comes from (fixed or a GPS), the beacon and the status report, more than the beacon alone. The header's marks that lead to it, its About and the manual say so too, in every language (Meine Station, Ma station, Mi estación, La mia stazione, Minha estação, 自局).
- **Fixed:** on Windows the desktop app's window, left maximized, came back after a close or a restart as a normal window the size of the screen with its bottom under the taskbar. The fix of 0.12.0 did not hold on Windows: it put the window's size and place together from the window's events, which pywebview tells each in a thread of its own and so in any order, and the size of the maximized window could be kept as the normal one. Now the window's placement is asked of Windows itself (GetWindowPlacement: the normal size and place, which Windows keeps whatever the window is, and whether it is maximized) when the window is closed to the tray, at Quit and when it has stopped moving, and given back to Windows as it was (SetWindowPlacement) when the window is opened from the tray or the app starts. A minimised window comes back as it was before. The first start after the update opens the window at the default size in the middle of the screen, since the size 0.12.0 remembered may be the wrong one. The app's log has a `window:` line for each save and restore, so a window that still comes back wrong can be seen in the support file.
- **Fixed:** station markers by the top edge of the map painted over the page's header. The page's own classes of the map (the crosshair of Choose on map, the replay) were bound to the box MapLibre draws in, and each time one of them changed the whole class list was written again, taking away MapLibre's `maplibregl-map`, the class that clips the markers to the map. They are on the map's own root now, which also clips whatever is in it to the map, whatever MapLibre's style does.
- **Fixed:** with **Internet stations** off, the replay still showed the stations of APRS-IS: their packets stay in the log for a week after the switch is turned off. It now plays only what was on the air near you (a station heard on the radio, a packet an iGate put on the air) and your own station and objects, as the map and the Stations table show them, and turning the switch while a replay is open asks for the replay again and plays on from the same time. The packets graphs, of the statistics card and of a station's card, and the speed graph count only what the radio heard too.

## 0.12.0

- **A menu on the map, and a statistics card.** A right-click on the map (a long press on a touch screen) opens a menu where the pointer is: Copy position (decimal degrees), Copy locator, and **Statistics**, which opens a card at the bottom right of the map with what the page has heard, counted up: the stations by how they were heard and what they run, the digipeaters and iGates, the ALOHA circle, the farthest stations direct and on the radio, the digipeaters most used, the packets in the database and in the last hour, the busiest station, the latest packets by kind and channel, and the radio's counters since the daemon started. At its top is a graph of the packets heard in each of the last 24 hours, counted by the daemon from its database (a new command, `packet_history`). It moves as packets come, Esc closes it with the station cards, and the browser remembers that it is open.
- **The trail of the station you pick is clearer.** Its track is drawn above the others, orange, heavier and solid whatever its age, on a pale edge so that it shows on any ground, with a dot at each position the station was heard at; the dots fade with the age of the position. The tracks of the other stations fade along their length as before.
- **Your reach on the map.** Your own station, when picked, has the pale circle a digipeater's range has, at the distance of the farthest station you heard direct, and the map is fitted to it.
- **The statistics card can be moved**: dragged by its head anywhere over the map, or with Alt and the arrow keys, and the browser remembers where it was left.
- A station's PHG, range, DF report or area is on its card itself, not under Details: a digipeater's reach is what one looks for first.
- In the Stations table Up and Down go from one station to the next, selecting it as a click does; Home and End go to the first and the last.
- In the object form Up and Down step the course and the speed by one, with Shift by ten.
- The setup guide ends with the Radio step: the Map step, which asked nothing and only said that the map was downloading, is gone, and so is the "Beacon every 30 min" line (the Beacon tab shows the beacon). The quiet line about the map's download and the **Map** mark at the top of the page stay.
- **Fixed:** the desktop app's window comes back where it was and maximized when it was left so. On Windows a maximized window came back as a normal window the size of the screen, a little off it; the size that was remembered was the maximized one. Now the size and place of the window as it is when not maximized are remembered, with whether it is maximized, and a place that is on no monitor any more is not used. The same on Linux and macOS.
- **Fixed:** the map did not come by itself when the setup guide was run again on a station that has a place and a detailed map. Leaving the Position step now asks the daemon for the map of the area whether the place is new or not, and the daemon downloads it unless the map it has covers the place at the radius of Settings → Map: a station whose map an earlier version made at 50 km gets the 150 km one, a move to another town gets its map, a move of a few km does not. Cancel ends it until the guide or a new place asks again.
- **Fixed:** a digipeater's range circle came and went with its beacons: a station that puts its PHG or RNG in one of several beacon texts lost its range at every beacon without it. The last range given is kept until the station gives another.
- **Fixed:** the heading of a trend graph (the weather card's, the statistics card's) grew when the pointer was on the graph and the card moved; it now shows the time of the latest reading when the pointer is away, and the one under the pointer when it is there, in the same room.

## 0.11.0

- **What's new in the update window.** The window that says a newer version is out now shows the release notes themselves: every version between yours and the new one, fetched from the project's changelog on GitHub. The release page is offered only when they cannot be fetched.
- **The map comes by itself, at the full radius.** The setup guide no longer asks you to download the map: when you go on from the Position step, NeoAPRS starts downloading the streets and names 150 km round your station (the radius of Settings → Map, which it used to make at 50 km), the guide's last step shows the progress, and a **Map** mark at the top of the page shows the percent until it is done. The Radius and Download map stay in Settings → Map.
- **Copy from a right-click.** A right-click (a long press on a touch screen) on a conversation in the list, on the call in a conversation's header, on a message bubble, on a station in Nearby, on a station card's head, on a bulletin, on a mail, on a packet or on one of your objects offers to copy the call, the message, the address, the packet or the name; the page says what it copied. The Stations table keeps its own menu, which has Copy call.
- The headers, tabs, buttons, labels, legends, table heads and menus of the page are no longer selected as text when the mouse drags across them; messages, packets, calls in cells and the facts of a card still are.
- The **Route** button of a conversation has the height of the page's other buttons.
- **Fixed:** "0.10.2 available" beside Check now was written in white on white; it is blue.
- The setup guide: the latitude, longitude and locator of the Position step are open the whole time and the place is plain text, not a button that folds them; the Symbol step shows the symbol in force as plain text and opens the full picker with **More symbols…**.

## 0.10.2

Bug fixes on the air and in the station book, and a tidier code base; nothing new to set up.

- **Fixed:** an object or item that another station posts under the call of a station you hear (the club's object of the local digipeater, say) no longer replaces that station on the map, and its kill no longer removes the station; a station that transmits under the name of an object heard before is the station from then on. An object or kill under your own call leaves your station alone.
- **Fixed:** a TNC that still types command-mode text after the KISS entry is not written to between two repeats of the entry; the first text is told at once.
- **Fixed:** a directed query written with a `?` at its end (`?APRSP?`) is answered like the plain one.
- **Fixed:** the comment after the bits of a telemetry report no longer starts with the comma that most senders put there.
- **Fixed:** a save of the settings from the page and the access key the daemon makes when the network is switched on can no longer overwrite each other; the port the radio was found on shows in the settings at once.
- **Fixed:** a daemon with no page open no longer builds the page's rows for nobody.
- **Fixed:** the Dummy radio's made-up stations cannot take over an object of yours; Find my radio gives the radio's line back when it is cancelled during the hold; a start that fails for any reason takes the parts down; a crafted session cookie is refused quietly.
- Under the hood: the unit factors in one module, one duplicate-window class for the digipeater, the iGate and the answers, one decoder shape in the parser, the inner field of a third-party packet once, and smaller cleanups.

## 0.10.1

Local info from stations near you, a clearer top bar, the call with an SSID list, and a calmer page; under the hood, more tests and tidier code.

- **Local info** (APRS QRU) is in the Objects tab: Ask, then a server's categories; it says what was sent and what arrived, with **Ask again**.
- An object's **Category** is a list in plain words (2 m repeater, fuel station…); received objects show in Stations with a Local info tag.
- The top bar always shows the **Radio**, and in a browser the **Server**; the footer is gone.
- A click on a top mark opens its setting and flashes it softly in yellow.
- **Call and SSID**: the call without -9, and an SSID list beside it (car, handheld, iGate…). Your stored call is kept.
- Station cards say how an internet packet got here: "Heard by iGate … via …" or "Sent over the internet, not heard on the air".
- The map shows a station's latest route and the one before it; a route through an iGate ends at the iGate.
- With **Internet stations** off, nothing from the internet shows.
- Stations → **Forget all** for a fresh start.
- Every form is a box, the Objects tab reads top to bottom, and buttons have one height.
- Status rows have an arrow only when there is more behind it; Reconnect is gone, the radio is found again by itself (also on a new COM port).
- Beacon tab: the status text hints at the frequency form radios tune to (145.500MHz).
- Help pictures say YOURCALL.
- **Fixed:** a QRU server no longer answers on top of the digipeaters, and its answers stay out of Messages.

## 0.10.0

Internet stations, local info (QRU), RX only, a world map and a Dummy radio to try it all, and a calmer, more consistent page.

- **Internet stations:** Settings → Internet stations → Enable shows APRS-IS stations within your map's radius; nothing is sent.
- Every station and packet says how it was heard: RF, iGate, Internet or Dummy. **Heard on RF only** hides the rest.
- **Local info (QRU):** Nearby → Ask asks stations near you for repeaters, events and places, by radio only.
- **RX only:** Settings → Radio → RX only sends nothing at all.
- **Beacon Off** stops only the automatic beacon; Beacon now and Send status now still send.
- Status marks at the top: RX only, Beacon off, GPS, Internet, Update. A click opens and highlights the setting.
- A world map comes with NeoAPRS; a detailed map of your area downloads by itself during setup.
- **Dummy radio:** made-up stations, messages and a QRU server, to try NeoAPRS without a radio.
- **Find my radio** and the **Terminal** in the setup, on Windows too.
- Help pictures in the (i) tips.
- One look everywhere: Enable tickboxes, one status row, one tag style, one soft palette, full-width tabs.
- Objects: a new object starts as a repeater with no place; Esc or Cancel empties the form.
- No toast when a setting changes; the update check is one row in Settings.
- Feedback: GitHub issues or e-mail, in Settings → About.
- **Fixed:** a station left in RX only by 0.9 can transmit again.
- **Fixed:** a QRU server no longer acks requests, answers by radio only and understands `?GROUP`.

## 0.9.1

Logs for support in one file, an About, a shorter project page with one-click downloads.

- **Settings → Help → Download logs** saves one file to send to neoaprs@oh2gba.eu when something does not work.
- Without a working page: `neoaprs support`, the Start menu entry **NeoAPRS support logs** (Windows) or **Collect support logs** in the tray.
- The access key and other secrets are never in the file.
- Errors in the page are now written to the log.
- **Settings → About**: version, licence, source, thanks.
- The project page is short.
- The release also has `NeoAPRS-Setup.exe` and `NeoAPRS-x86_64.AppImage`, so a link to the latest one downloads at once.
- Windows: uninstalling or updating no longer finds the app's files in use.

## 0.9.0

NeoAPRS can be a moving station: the beacon follows a GPS and is sent by SmartBeaconing, the Beacon tab is rebuilt around one choice of where the position comes from and one Beacon choice that switches the beacon off, a place and a symbol are chosen the same way everywhere, the map shows one range circle at a time, and the Windows installer closes NeoAPRS itself.

A moving station.

- **Position** is the first choice of the Beacon tab's Station group (the setting `gps/source`): **Fixed** (a station at its location, as before), **A GPS via gpsd** (`gpsd`, read at `gps/host`, `127.0.0.1:2947` by default) or **A GPS on a serial port** (`serial`, the NMEA sentences of a receiver on `gps/device` at `gps/baud`, 4800 by default; `socket://host:port` reaches a receiver behind a TCP serial server). The choice alone makes the station a moving one or a fixed one.
- The **GPS port** is picked from the serial ports of the system as the radio's port is: **not set** first (a GPS is never searched for), the ports listed, **Refresh** for a cable just plugged in and **Other...** for a path or a `socket://host:port` typed. A GPS chosen without its port or address is not refused: it waits as Connecting and says **no port set** or **no address set**, and nothing is opened until it is given. The GPS is read as soon as a source is chosen, so the fix can be watched before the first beacon, and the log says `gps: reading` and `gps: off`.
- It is sent by **SmartBeaconing** (HamHUD's, as Dire Wolf and APRSdroid have it): the first fix at once, then by time, faster the faster you go, and a turn at once when the course changes by more than the turn angle plus the turn slope divided by the speed in miles per hour, not sooner than the turn time after the last beacon.
- **Travelling** (`beacon/travel`) sets the numbers of SmartBeaconing, in four presets and nothing else to set: **By car** (the default, Dire Wolf's numbers: every 30 minutes at 8 km/h or slower, every minute at 100 km/h, a turn of more than 30 degrees, at least 15 seconds apart), **By bicycle** (4 and 30 km/h, 35 degrees, 20 seconds), **On foot** (1.5 km/h, every 2 minutes from 7 km/h, 45 degrees, 60 seconds, a smaller turn slope) and **By boat** (3 and 40 km/h, 20 degrees, 30 seconds). The other presets are NeoAPRS's own choice.
- The beacon of a moving station is a **compressed position** with course, speed and altitude (13 bytes, then `/A=aaaaaa` and your comment, which is cut to the 40 characters a compressed report may carry). There is no PHG and no 20-minute floor. A fixed station's beacon is the plain position, as it was.
- **No fix, no beacon.** With no fix, or one older than 2 minutes, nothing is sent: **Beacon now** is refused with the reason, `?APRSP` is not answered, and the home position is never sent in its place, because a station that seems to jump home is worse than a silent one. The page says why.
- `?APRSP` and **Beacon now** send the position as it is now.
- **On the map** your own station is at the GPS fix with its course, speed and altitude, moving every few seconds once you have gone 10 metres; the distance and bearing of every station and the ALOHA circle follow. A GPS that is lost leaves your station where it was last seen, and with **Fixed** it is at your location. The location you gave stays stored while a GPS is chosen and is where you are until the first fix.
- **Follow my position**, a button at the top right of the map while a GPS is chosen and has a fix, keeps the map centred on you; a drag of the map, the loss of the fix or choosing Fixed lets go.

The Beacon tab.

- A **beacon status** stands at the top of the tab, in the look of the radio's status: a label, one coloured pill and plain lines, with **Beacon now** at the end of the first. A fixed station says **Last beacon 4 min ago · next in 56 min (every 60 min)**, with the full time on hover. A moving station says the GPS (the pill is its state: off, connecting, no fix, fix or stale; the line is the fix, or what it is connecting to, or why there is none) and, under it, what SmartBeaconing does (**SmartBeaconing: next timed beacon in 42 s, last sent 12 s ago (turn)**, or **No beacon: no GPS fix**).
- Only what applies to the **Position** stands under it: the address of gpsd, or the port and speed of a serial receiver, or for **Fixed** the location. The **Antenna** heading (PHG) is for a fixed station only, **Travelling** for a moving one, and the preview of the packet makes no PHG for a moving station.
- **One control for the beacon.** The **Beacon** choice is **Off**, **Every 30 min**, **Every 60 min** or **Every 3 hours** for a fixed station, and **Off** or **On (SmartBeaconing)** for a moving one; `beacon/interval_min` 0 is Off for both, and it is off by default, so a moving station chooses **On** before it sends anything.
- **Off sends no beacon and no status report.** The timer and SmartBeaconing wait, **Beacon now** and **Send status now** are disabled with a tip that the beacon is off (and the daemon refuses them with that reason), and a status that came due goes out at the first poll after the beacon is on again, if it differs from the last. Messages, acks, answers to queries, your objects and bulletins and the digipeater go on as they do.
- **What belongs to the beacon is greyed out, not hidden, while it is off:** Travelling, the comment, the Antenna heading, the path in Advanced and the whole Status group keep their values and are not changeable; the headings still open, and the Station group is never greyed. The beacon status keeps showing the GPS of a moving station, with **Beacon off** on the line under it, so that the fix can be watched while nothing is sent.
- **The Transmit switch is gone from the page.** Receive only, for a station that must never key the transmitter, is the daemon's setting `station/transmit` (`true` by default; `neoaprs db set station/transmit false`, taken at the next start), and a station that had it keeps it. The amber **Receive only** badge in the header stays, as a plain badge: it is no longer a button, and its hover title says what it means and where it is set.

The forms, made consistent.

- **One Location control** in the Beacon tab, the Objects form and the setup guide's Position step: a row with a plain **Choose on map** button and, beside it on the same line, the place as text ("60.42944 N, 24.14524 E · KP20bk"; it wraps under the button on a narrow panel). A click on the place opens the entry under the row with the latitude, the longitude and a Maidenhead locator (the centre of its square), each following the other, applied as the fields of that form are (in the Beacon tab on Enter or when they are left, **Esc** puts the place back). The entry is closed until you click the place ("Not set" is the thing to click), opens by itself when a coordinate is refused, and is open from the start in the setup guide, where a new station has no place. The **Enter coordinates** heading is gone, and so is the blue of Choose on map: the one main action of the setup guide is Next.
- **One Symbol control** in the same places: the picture and its name are the control (plain content with no frame and no arrow, lit by the pointer and the keyboard focus; for a screen reader it is "Change symbol"), and a click opens the picker. The **Change** buttons and the setup guide's **More...** are gone.
- **The Objects tab has no New and no Edit.** A row is selectable like a row of the Nearby tab: a click or Enter highlights it, selects the object on the map (its card, the map goes to it) and puts it in the form under the list, which is always there; its main button reads **Save** for a selected object and **Add** for a new one. **Esc** leaves the selection and clears the form, and a plain **Cancel** beside the main button does the same on a touch screen. The x of a row stays. On a phone the list keeps its own share of the height and scrolls, and the form scrolls inside its box with its buttons in sight.
- **The Notifications group has a box for each device:** "On the NeoAPRS computer" (the alert and its command, with the Test button) and "In this browser" (the choice of this browser and its tests), each with its name on it.
- **The Map group is one row:** the Radius with its field and unit and, at the right end, a plain **Download map** button ("Download again" when there is a map), as the Test button sits on the Command row; "Map downloaded 21 Oct", the progress and a failure are under the row. The setup guide's map step is the same row.
- **The Packets tab on a narrow panel** (under 520 px: a phone, or a panel dragged narrow) shows each packet as one block, the time and direction, the packet line, and the route and the summary in small text under it, in place of squeezed columns.

The map shows one range at a time.

- The range circle of a digipeater is drawn for the station that is selected, and only for it: **Show range**, the tickbox of the Nearby tab that drew the circles of every digipeater at once (and ran together into a mess with a dozen of them), is gone, with the choice it kept in the browser. When the selected station is a digipeater of the Nearby tab that gave a range (PHG, else RNG) it has its pale circle under the markers; with nothing selected, or a station that is no digipeater or gave no range, there is none.
- A digipeater that gave a range is not flown to when it is picked: the map zooms in or out so that its whole circle is in view, clear of the edges and the cards, whether it was picked in the Nearby tab, in the Stations table or by its marker. Any other station is flown to as before. Letting go of the selection takes the circle off and does not move the map.

What is heard decodes as the specification says.

- A compressed position that moves due north (course 0 with a speed) is read as going north, not as having no course.

On Windows.

- The installer, run over a NeoAPRS that is running, no longer asks to close two applications (the tray app and the daemon): it ends both cleanly itself before it looks for files in use, the daemon the way Stop NeoAPRS ends it, and Windows's own check stays as the safety net.

Upgrading from 0.8.2.

- The database is migrated to version 20 at the first start (a copy is made into `backup/` first, as always). For a database of 0.8.2 the two steps change nothing you have stored, and a fixed station beacons as it did.

For development.

- `scripts/gps-replay` (`neoaprs gps-replay`) plays a made-up drive as a gpsd on `127.0.0.1:2948`: a car that sets off, goes round a rectangle of streets at the speed you give, slows for the corners and stops for 90 seconds in the middle of a leg, lap after lap, so that a daemon with `gps/source gpsd` and `gps/host 127.0.0.1:2948` beacons as a car would.
- The wire has a new topic `gps` (the latest fix, its state and what SmartBeaconing did last), described in `PROTOCOL.md`.

## 0.8.2

What is heard tells more and the station answers more: the voice frequency a station gives, storms and signposts decoded, a Nearby tab with the digipeaters, voice frequencies, iGates and the stations in simplex range, `?APRSH` and the QRU server answered, and a Bluetooth LE TNC as a port.

What is heard shows the voice frequency, the hurricanes and the signposts.

- A station, repeater or net that gives its voice frequency the way the specification asks (`145.775MHz T118 -060 R40k` at the start of the comment of a position, an object or an item, or of a status text; or an object named by its frequency such as `145.775-A`, with `T079 R25m` as its comment) has it shown on its card as one line, "145.775 MHz, tone 118 Hz, -600 kHz, range 40 km", with the CTCSS tone, the DCS code, the 1750 Hz tone burst, narrow modulation, the offset (or simplex), the range and a separate receive frequency when it sends them, and in the packet's details. It leaves the comment. A frequency that is not at the start of the comment in that form (`QRV 145.500MHz`, `145.500 MHz`) stays text. Nothing is tuned: it is shown, not sent to a radio.
- The storm data of a hurricane, tropical storm or tropical depression object (the symbol `@` with `/HC/150^200/0980>090&030%040` after its course and speed) is shown in the details of its card in words: the type, the winds and gusts, the central pressure and the radius of each wind in kilometres. It leaves the comment.
- A signpost object or item (the symbol `\m` with `{55}` at the start of its comment) shows the characters on its map marker, as a small yellow sign without the name under it, and in the details of its card. The braces of any other symbol, such as the width of an area object's line, stay in the comment.

A Bluetooth LE radio is a port.

- A KISS TNC that talks over Bluetooth LE is reached with the port `ble://AA:BB:CC:DD:EE:FF` (on macOS the identifier the system gives the device, which has no address to show): the Mobilinkd TNC3 and TNC4, the CA2RXU LoRa APRS Tracker with Bluetooth set to BLE and KISS, and the other devices of the specification of KISS over BLE (the PicoAPRS V4, the B.B. Link adapter for the Kenwood TH-D74/D75, the UV-PRO family). It needs the extra `ble` (`pip install 'neoaprs[ble]'` or `uv tool install 'neoaprs[ble]'`, bleak 3.0.2), which the open asks for by name when it is missing. It has not been tried with a radio: it is tested with a fake device only.
- The device is found by its address, connected, and its GATT services are looked at: the BLE KISS service of the Mobilinkd and the aprs.fi apps first, then the Nordic UART Service, and the log says which one connected. `ble://AA:BB:CC:DD:EE:FF/nus` (or `/mobilinkd`, or the UUID of a service, whose characteristics are found by what they can do) names the one to use. KISS is written without a response where the characteristic allows it, in pieces of what the link takes, and what the device notifies is read like the bytes of a serial line. A device that goes out of range or is taken by a phone is a line that dropped and is opened again, like a Bluetooth or TCP port.
- The radio guide has the Bluetooth LE steps (the extra, BlueZ on Linux, the address, one connection at a time), says which radios offer KISS over LE, and has a section on the LoRa APRS firmware of CA2RXU: the iGate serves KISS over TCP on port 8001 (`socket://<ip>:8001` or the host and port of KISS over TCP), the Tracker KISS over Bluetooth LE.

Queries are answered more completely, and objects can wait to be asked for.

- `?APRSH` is answered. A station that sends your call `?APRSH N0QBF` (a blank after the query or not) gets a message that tells in which of the last 8 hours N0QBF was heard, the way the specification's example does: `N0QBF HEARD: 1 3 2 . . 4 5 6`, the last 60 minutes first and a dot for an hour with none. A station you never heard is answered `N0QBF NOT HEARD`. The packets come from the packet log. The same station asking again within half a minute is answered once, as for the other queries.
- The general queries `?WX?` and `?IGATE?` are recognised and left alone, as the specification allows for a station with nothing to answer them with: NeoAPRS has no weather report of its own to send and is no iGate. The log notes them at the debug level.
- An object or item can have a **QRU group** and be sent **only when asked**. A station that sends a message to the addressee `QRU` with `INFO` gets the groups you keep near it (`de OH2GBA-10:FOOD(3) FUEL(1) Max 5@50km`); with the name of a group (`FOOD`) it gets the objects of the group near it, the nearest first, at most 5 at 10 seconds apart, and a closing message (`Sent 3 FOOD Objects Max 5@50km de OH2GBA-10`); `NEXT` gives the following ones, and a distance after the word (`FOOD 250`) is a range in kilometres. This is the QRU server of APRSISCE/32 and YAAC. An object that is only sent when asked is not on the decay schedule at all: nothing goes out when you make it, and killing it removes it at once. `?APRSO` gives it too.
- The Objects tab's form has the fields QRU group and Send only when asked, and the list shows the group of an object and "sent only when asked". A message to `QRU` is not a message to you: while you keep no group it is kept as an overheard message, and while you do it is answered, acked when it has an id, and not kept.

What is around you.

- A new tab, **Nearby**, after Stations, shows the local APRS infrastructure at a glance, as four lists made from the stations heard, each nearest first with the distance and the bearing as the Stations table shows them ("none yet" for an empty list). A click on a row opens the station's card and flies the map to it, as in the Stations table.
- **Digipeaters**: the stations that repeated packets you heard and the stations with a digipeater symbol, with how many packets each repeated, the range it gave in a PHG or a range report, and **Show range**, which draws a pale circle of that range round each of them on the map. A call heard repeating that never sent a packet of its own is listed too.
- **Voice frequencies** of every station, object and item that gave one, as its card shows it ("145.775 MHz, tone 118 Hz, -600 kHz"), and who reported an object. **Heard direct** lists the stations in simplex range, with when each was last heard direct.
- **iGates**: a station that puts what it took from the internet on the air is counted for it. The station book keeps how many third-party packets each station put on the air (`gated`), and whether it said `IGATE` in a capabilities packet (`igate`); the tab lists those and the stations with the iGate symbol. A station that is only ever heard wrapping other stations' packets is not a row, and is not counted.

## 0.8.1

A radio that is never typed into in command mode and finds its port again, what is heard decoded as the specification says, and a release that is run again instead of retagged.

The radio comes back by itself.

- A radio switched on again after hours off, whose TNC was still starting and missed the KISS ON, stayed in command mode until NeoAPRS was restarted, and the beacon that was due was typed into it. Now a TNC that still types text 10 seconds after KISS ON, with no KISS frame since, is sent KISS ON again (every 10 seconds until it takes), and nothing is transmitted while it is in command mode; the radio's status line says so, and the warning goes once KISS frames come.
- A radio the search for the radio found by its `cmd:` prompt was taken for ready at once, and the first frame (the beacon that was due at the start) was typed into its TNC in command mode and never went on the air. The TNC that the search finds typing text is put into KISS right at the open, and nothing is sent to it before that has settled.
- A line of monitor text with one letter outside ASCII (an `ä` in a comment, a byte of a Mic-E position) blinded the detection of command mode for the next 4 KB of text, so a TNC that had fallen back into command mode was not put into KISS again. Each line is judged by itself now.
- A radio that came back from silence with a KISS frame split over two reads was sent `KISS ON` into KISS mode: the packet that woke it and the next seconds were lost, and the log said "entering KISS" wrongly. A piece of a frame is waited out; the next bytes decide.
- The keep-alive no longer types the KISS entry into a TNC whose answer to the check was a KISS frame (it is in KISS already); a Kantronics TNC's monitor lines (`<UI>:`) count as command-mode text too; and a TNC that keeps typing text after `KISS ON` (the wrong TNC type chosen) is sent it again after 10, 20, 40 s and then every minute, told in the log once, not every 10 seconds for ever.
- The search for the radio (and the search that stands in for a named port that cannot be opened) looks at the ports again every 10 seconds while it listens: a radio plugged back in, or a port another program has let go of, is opened and heard, and a port that went away is dropped. Before, a port that appeared after the search had started was never heard while another one kept talking.

The release.

- A tag run that failed is run again with "Re-run failed jobs" and never by moving the tag: every artifact may be written over, the release is made as a draft and published only when every file is on it, and a run on a tag whose release exists writes the files and the notes over again. A version with a dash (`1.0.0-rc1`) is a pre-release, never "latest". `gh workflow run release.yml --ref v<version>` publishes an existing tag again.
- The `verify` job stops a release in its first seconds when the changelog still has notes under Unreleased, when the committed page was not built with the version, when the tagged commit is not on master, or when CI has not passed for it (a run still going is waited for, up to 20 minutes). The build tools and the uv cache are kept between runs, and a push to master is no longer cancelled by the next one.
- The screenshots no longer show the version in the footer, and the update shot takes its "next version" from the code, so a release re-shoots them only when the page changed; the version page notices a new release within ten minutes instead of an hour.

What is heard decodes as the specification says.

- A Mic-E packet from a Yaesu or another radio of the newer kind whose text began with four characters that could be hexadecimal (`1296 MHz on request`, `CAFE`, `2024 trip`) lost those characters, and kept the radio's type code: the obsolete telemetry of the first Mic-E units took them. A text that ends with a known type code is the radio's whatever it begins with. The device of such a station is identified again.
- An area object (a circle, a line, a box drawn by a station) was fifteen times too large: its offsets were read by the scale of the original specification, which the 1.1 addendum corrected to 1500. The specification's own example, 4 minutes of arc each way, now reads as that.
- A Mic-E position with ambiguity (its latitude digits blanked) said it was exact; it now carries its ambiguity like an uncompressed one, and the page can show the circle.
- A status, or a Mic-E text, that began with a six-character grid and a space (`IO91SX hello`, `KP20LE QTH Helsinki`) was read as the four-character grid with a symbol made of the sub-square letters, and placed the station 100 km wide; it is text now, as the specification has a grid followed by its symbol only.
- A Mic-E altitude is read right after the type code (and the grid) only, as the specification places it; three characters and a brace inside the text (`see you QRT}`) are text, not an altitude of 392 km.
- The probes form of PHG of APRS 1.2 (`PHG72604/`, the beacons an hour then a slash) is read as the PHG it is, and the digit and the slash no longer start the comment.
- Test data (the `,` kind) with a `!` inside is no longer taken for a position.
- A position whose timestamp was no time (the 32nd of the month, the 60th minute) was dropped whole; it is kept now, without a time. A station whose clock runs up to an hour ahead of yours is read as now, not as last month (it was five minutes).
- A query that carries a message id (`?APRSP{25`: the specification gives a query no id, but some radios number it) is acked, so that the radio does not send it five times; the answer is sent as before.

## 0.8.0

A radio that hears more, a Receive only switch, station cards that say what a station runs, a time on the map you choose, the ALOHA circle, a Settings → TNC group that folds and finds your radio, and buttons of one size.

The radio hears more.

- The keep-alive asks the TNC whether the radio is there only after 10 quiet minutes (was one minute), and after a random minute or two more. The check takes the TNC out of KISS and back, which deafens it for a few seconds; after one quiet minute it fell again and again on the next beacon of a station that sends one a minute, so a thin hour on the channel became a nearly silent one. A radio switched off is noticed within about 12 minutes. One switched off and on again while it was in KISS is put back in KISS at once: its TNC starts in command mode and types what it hears, and text after KISS frames now means that (it used to wait for the next check).

Receive only.

- A new switch **Transmit** at the top of the Beacon tab, with the choices **On** and **Receive only** (the setting `station/transmit`, `true` by default, also for `neoaprs db set`), for the days you want to listen and not transmit. While it is off nothing at all is transmitted: no beacon, status, message, ack, answer to a query, object, bulletin or digipeated packet. The page shows an amber **Receive only** badge in its header, beside the title, on every screen size; it opens the Beacon tab. The setting is kept in the database.
- While it is off, **Beacon now**, **Send status now**, a new message (a retry too), an email, an object and a bulletin are refused at once with the coded error `transmit.off` ("Receive only: nothing is sent" in the toast, in all seven languages). The messages already being sent wait: no attempt is used up, none fails, and they go on when it is switched on; the acks of received messages are not sent. A beacon or a status that came due goes out once after it is switched on, never as a burst.

Station cards.

- A new row, **Device**, says what the station runs ("Kenwood TH-D74", "APRSdroid", "OpenTracker"), from the destination call of its packets (with the list's wildcards) or, for a Mic-E tracker, from the type code at the ends of its comment. It is left out when the station is not in the list. The names come from the APRS device identification list of Hessu, OH7LZB (aprsorg/aprs-deviceid, CC BY-SA 2.0), a snapshot of which the program carries (`scripts/gen-devices.py` refreshes it; the daemon never fetches it) and credits in the (i) on the map and in the README.
- The antenna of a PHG report (in the **Details**) shows the direction it favours as a small arrow, the same as the bearing in the Stations table (a small circle for omni), with the compass point and the degrees as its hover title, in place of the degrees in the text.
- **Packets** in the details says how many of them came in the last hour: "312 · 14 in the last hour". The count is kept for each minute, read from the packet log at the start, and moves on every minute. Your own station and your objects, which are not heard, show the total only.
- A station card has a **pin** beside its cross (on a tablet and a desktop). A pinned card stays on the map past **Esc**, **Close all**, a click on the map or on another station, and a reload of the page, in the place it stands, until its cross is clicked (the cross unpins and closes it). The pin is filled while it is on, says so to a screen reader, and has the hover title "Pin card" or "Unpin card" in all seven languages. A card opened later goes to a free place and never on a pinned one. The pinned calls and their places are remembered in the browser (localStorage), not by the daemon. The route of a pinned card is drawn only while its station is picked: Esc or a click on the map leaves the pinned cards open and marked, without their route lines.
- A card that was moved low and then grows (**Details** opened, a weather card's graphs loaded) moves up as far as it needs to be whole inside the map, and no further, and does not get a scroll bar for it; only a card taller than the map is put at its top and scrolls. Another card never moves for it.
- The card's field **Hide from map after** is gone, with its words in all seven languages: how long a station stays on the map is one choice for all of them, **On map for** in the Stations tab (below). A timeout stored for a station has no effect any more, and is cleared once at the first start of this version (migration 17): one line in the log for each station with the old value, a row that held nothing else is deleted, and the path and RF only of the station are not touched.

The map and the Stations tab.

- The Stations tab has a choice **On map for** in its filter row: 1, 3, 6, 12 or 24 hours after a station's last position (3 by default). It is one setting of the daemon, `map/station_hours` (also for `neoaprs db set`), so every browser and device shows the same, and a change applies at once with an Undo. The map, the tracks and the dimmed "timed out" rows of the table follow it. Your own station and objects never leave the map, and the daemon still keeps stations for 7 days.
- The ALOHA circle of Bob Bruninga, WB4APR, is drawn round your station: a thin dashed circle, under the markers, with its radius as the hover text ("ALOHA circle: 42 km"). It is the distance within which the stations heard on the radio would fill the channel; a packet for a station beyond it is hard to receive reliably. The daemon works it out by WB4APR's method ("The ALOHA Circle", aprs.org, 2011) once a minute from the stations heard in the last hour, nearest first, each by what it sends in half an hour (a moving mobile 15 packets, any other mobile 7, a weather station 6, a digipeater 3, any other station 2, and each digipeater nearer than a station makes the packets of the stations beyond it count once more), until the sum reaches 1800, the packets a 1200 baud channel carries in half an hour. Without a position, or with too few stations heard to fill the channel, there is no circle.
- The tickbox **with position only** of the Stations list is gone: the stations without a position show as they do with it off.

Weather graphs that bridge the gaps.

- A weather card's graphs (temperature, pressure, wind and gusts) draw each line as one smooth curve through the readings, across the hours where the station sent none, where a gap used to leave short broken pieces and lone dashes. The curve is a monotone cubic (Fritsch-Carlson): it never rises above or falls below the readings it runs between, so a pressure curve does not invent a peak. It starts at the first reading and ends at the last, and a single reading is still a dot.
- The lighter band between the wind and its gusts follows the same two curves. The rain stays bars, with no bar for an hour with no reading.

The Settings tab's TNC group and Find my radio.

- The group is one line, the radio status with a small **Reconnect** at its end, and an arrow in front that opens the rest: the type of TNC, the port, the speed (or the host and port of a TCP type) and the **Terminal**. It is closed unless the radio is not connected.
- **Find my radio** (Linux), a button behind the arrow, finds the radio by itself: it tries the ports of the search for the radio, and with the default search the paired Bluetooth devices, one after the other at 9600, 57600, 19200, 38400, 115200, 4800 and 1200 baud, and stops at the first TNC that sends KISS or answers a carriage return with command-mode text, which the TNC types' own steps then put in KISS. It writes nothing but that carriage return and those steps, never to the air. The port, the speed and the type go into the settings like any other change, with **Undo**. The toast shows the port it is trying, with **Cancel**; when nothing answered it says so.
- The settings `serial/pattern` and `serial/skip`, which are for `neoaprs db set` only, have no leftovers on the page any more.

Messages, email and objects.

- A message of yours that is no longer being sent and was never acked (failed, unconfirmed, refused or cancelled) has a small trash can beside Retry: pressed twice, it deletes the message from the conversation.
- **Esc** in the box to write a mail closes the list of addresses used before; with none open, it clears the address and the text being written.
- The Objects form no longer has a choice between Object and Item: a new one is always an object, which is what the specification recommends on RF. An item you made before is still in the list, on the map and on the air, and can be changed and killed until you delete it.
- **Course** and **speed** of the Objects form are behind a closed **Moving** heading, since most objects (a meeting point, a repeater) do not move. It opens by itself for an object that already has either; an empty fold means neither is sent.

Nothing moves when a button answers.

- The answers of **Check now**, the alert command's **Test**, **New key** and **Test sound** / **Test pop-up** are said in the toast at the bottom, like the other notices, not beside or under the button (where they pushed the (i) aside). When Check now finds a newer version, the update window opens.

Buttons of one size.

- Every text button, input and select of a form or a toolbar is now the same height (32 px) on every tab, in the setup guide, the update dialog and over the map: Reconnect, Download in the map note, Close all, Message these, Done and Cancel of the map bars, the news link and Update now were smaller or larger, and a select was taller than the inputs beside it. Only Retry, Cancel, Copy, Route and the weather hours stay compact (24 px), and on a touch screen every control is still at least 40 px. The button that is the action of a row (Test sound, Test pop-up, Check now, Find my radio, Download map, Choose on map) has one least width, like Beacon now.

Pages that keep up.

- A page left open loads itself again when the daemon it reconnects to serves another build of the page, not only another version. Once for each build, as for a version.
- The hover text of the version in the footer is a sentence in the page's language, "NeoAPRS uses 0.3 % of one processor core and 56 MB of memory, running for 3 h", not "0.3 % · 56 MB · up 3 h".

The log.

- The lines of the database migrations (for the upgrade that put the settings that are not on the page back to their defaults: one line for each, with the value it had) are on stderr too, so that `journalctl --user -u neoaprs` has them, not only `neoaprs.log`. `neoaprs db set` on a database of an older version says them on its stderr. Their logger is `neoaprs.migrations`.
- When the daemon's stderr is no console (a pipe, a file, the journal) it is written in UTF-8, so that a line with a character the system's code page lacks (the arrow of "14 → 12" on Windows) is not lost.

For developers.

- The wire has the station row's new fields `device` and `packets_hour`, the topic `map`'s new field `aloha_km`, and the field `page` of `hello` (the name of the page's main script, which the daemon serves). The commands `set_station_timeout` and `clear_station_timeout` and the field `hide_after_min` of `station_prefs` are gone, and the daily clean-up no longer keeps a station for a timeout of "never".
- The setting `map/hide_after_min` is not used again; the page's limits `LIMITS.station.hideAfterMin` became `LIMITS.station.hours` and `defaultHours`.
- One button size: the rule is in `CONVENTIONS.md`, and `ui/src/styles/buttons.test.ts` holds it.

## 0.7.0

The page in seven languages, an update you can start from the page, a menu on the Stations list with APRS queries, messages that choose their own path, station cards you can move, and closer to the APRS standard.

The page in seven languages.

- The page in English, Deutsch, Español, Français, Italiano, 日本語 and Português (Brasil). It starts in the browser's language when it has it; **Language** at the top of the Settings tab changes it for this browser. The translations wait for native-speaking hams to read them: corrections are welcome.
- Numbers are written with the language's decimal point and the weekdays of the graphs by the language, from `Intl`. A refusal of the daemon is said in the page's language when the catalogue has the refusal's code, else with the daemon's English sentence.
- The zoom buttons and the label of the map are said in the page's language (the map engine has English only), and **never**, for a station's timeout, in German, French, Japanese and Brazilian Portuguese (typing the English word still works).

Updates that do themselves.

- **Update now** for the Windows installer and the AppImage: on a click, NeoAPRS downloads the file of exactly the announced version from the GitHub release and its `SHA256SUMS`, checks the file's SHA-256 (a file that does not match is deleted and nothing is installed), installs it and restarts. Windows runs the installer without a window, which starts again what was running; an AppImage is replaced under its own name, the old file kept as `.old` until the new version runs (one started with `--appimage-extract-and-run`, on a system without FUSE, starts again the same way). The progress, a Cancel while it downloads and a failure in plain words are in the window, with the steps by hand.
- The update is a window in the middle of the page (the whole screen on a phone): "NeoAPRS <version> is available", the version you have, what is new, then the steps for the way this copy was installed, in plain words, each file a button and each command with Copy. The .deb gets the package of the machine's architecture and one `apt` command; pip the release's wheel.
- A phone shows the newer version in the header too, because its map has no footer.

The Stations list.

- A row has a menu: a right-click on it, a long press on a touch screen or the **...** button at its end opens it where the pointer is. It has **Message**, four questions to the station, **Ask for position**, **Ask for status**, **Ask what it hears direct** and **Trace the route** (the directed queries `?APRSP`, `?APRSS`, `?APRSD` and `?APRST`), **Show on map**, **Copy call**, the **QRZ page** and **Forget** (asking twice). The questions are for the stations that take messages; your own station and objects have Show and Copy call (and Forget where the row has it). A phone's row has the envelope and the **...** only.
- A question is sent once, as a message with no message number, and is not repeated or waited for; the same question to the same station is refused for 60 seconds, and one to a station that is not known or takes no messages is refused. The conversation shows it as a grey line, "You asked for its status", and the page says "Asked OH2XYZ for its status" in a toast.
- Each row has, at its right end, an envelope that opens the conversation with the station and a trash can that forgets it (it asks twice), so that neither needs the card. The envelope is the one picture of "message" on the page: the header's count of messages not seen and the **Message OH2XYZ** button under an empty result have it too.
- Fixed rows drawn over each other in the table.

Station cards.

- A station card can be moved: drag it by its head (the symbol and the call) anywhere over the map, or move the focused card with Alt and the arrow keys. It stays in the map and keeps its place while it is open. Moving a card never moves another: every other open card stays exactly where it is on the screen and the moved card's place stays empty, and closing a card does not make the others close up. A newly opened card goes to the first free place in the row, never on top of a card; **Close all** and **Esc** start the row again from the left. The map keeps a marker clear of a card where it stands. Not on a phone, where the card is a bottom sheet.
- **Forget** on the card is the trash can of the other lists, "Forget OH2XYZ" on hover, with the same second press to make sure.

Messages find their way.

- A message chooses its path by itself, attempt by attempt. If you gave the station no path of its own and it has been heard recently by a good path, attempts 1 and 2 go by that path and attempts 3 and 4 by the beacon's. A good path is: heard **direct** at least twice in the last 60 minutes, else the latest named route that at least two of its packets came by in the last 60 minutes, turned round (not one with an unnamed hop, one from the internet, or more than 3 digipeaters). The choice is made when each attempt is sent, so a route learned meanwhile counts. A path of the station's own is used for every attempt; RF only still adds `RFONLY`; `EMAIL-2`, bulletins and groups go by the beacon's path. The delivery chain of a message shows the path of each attempt.
- The **Route** box of a conversation says what is used in one line: **Automatic: via OH2RDG,OH2RCH-2, then WIDE1-1,WIDE2-1**, **Automatic: direct, then WIDE1-1,WIDE2-1**, **Automatic: WIDE1-1,WIDE2-1**, or **Your path: ...** when you set one. An empty field is the automatic choice; the x gives it back; the word **DIRECT** is a path of no digipeaters. (An empty path of a station used to mean direct: stored paths are not changed, only typing an empty one now clears it.)
- A conversation opens scrolled to its newest message and stays there while it fills in; scrolling up to read older messages is left alone.

Settings.

- The Location is a row like the Call above it: the word **Location** in the label column and, in the input column, the **Choose on map** button (the whole width on a phone), the place as one line under it and **Enter coordinates** under that. The button is **Choose on map** (was "Pick on the map") in the Beacon tab, the Objects form and the setup guide's Position step, in all seven languages.
- On a phone the access key in the Settings tab has a line of its own with its button under it, and the Kind choice of the Objects form keeps room for "Object (recommended)".
- Objects: the form's position has the same Location row; **Esc** closes the form without saving, as Cancel does, unless the focus is in a field that still has text. While the map waits for a click, Esc ends that first.
- The Beacon tab's Advanced path is one choice, **Recommended (WIDE2-1)** or **Recommended (WIDE1-1,WIDE2-1)**, **Direct only (no digipeaters)** or **Custom...** (a field for the calls, applied on Enter or when it is left). An empty path is never "no digipeaters": a database whose `beacon/path` was cleared (it meant none) is changed once to Direct only, so that nothing starts to digipeat after the update. In the database an empty `beacon/path` is the recommended path and `DIRECT` is none; the path of an object or item may be `DIRECT` too.
- Settings that are no longer on the page go back to their defaults once: at the first start of this version `map/maxzoom`, `map/source`, `update/url`, `serial/pattern` and `serial/skip` lose what was stored for them (they stay settings, for `neoaprs db set`, and a value set after that is kept), and the stored rows of the settings that no longer exist (`messages/attempts`, `log/keep_days`, `update/check`, `tnc/check_sec`, `tnc/watchdog_min`, `map/hide_after_min`, `beacon/destination`, `beacon/compressed`, `beacon/dao`) are deleted. Each reset is a line in the log with the old value. `web/port` and `web/allowed_hosts` and every setting on the page are not touched.

Closer to the APRS standard.

- The **recommended path** depends on the kind of station, and there is no setting for it: it comes from the station's **symbol**. A moving or carried one (car, truck, van, bus, jeep, motorcycle, bicycle, jogger, wheelchair, boat, ship, canoe, yacht, aircraft, helicopter, glider, balloon, snowmobile, horse, farm vehicle, recreational vehicle, ambulance, fire truck, police car, rover, with any overlay) is recommended **WIDE1-1,WIDE2-1**; any other symbol is a fixed station and is recommended **WIDE2-1**, as a fixed station that reaches a wide-area digipeater directly needs no fill-in hop. The Path choice says which and follows the symbol when you change it; its (i) tells why. Beacon, status, objects, bulletins, answers to queries, `EMAIL-2` and the fallback of the automatic message path all use it.
- **Updating keeps your path.** Earlier versions stored `WIDE1-1,WIDE2-1` as the value of `beacon/path` (it was the default), so it cannot be told from a choice: the update makes that stored value empty, which is the recommended path, so a fixed station moves to `WIDE2-1` and a moving one stays on `WIDE1-1,WIDE2-1`. Any other path you have (`WIDE2-2` or `WIDE2-1` typed in, `DIRECT`) is kept as it was and shows as Custom or Direct only. Choosing Recommended now stores the empty setting, not the calls.
- The **beacon interval** is Off, every 30 minutes, every 60 minutes or every 3 hours (was Off, 15, 30, 60). The APRS net cycle is 20 minutes for a path of two hops and routine operation is 30. The daemon takes 20 minutes at the least: a stored 15 (or any value from 1 to 19) is raised to 20 with a line in the log, and a stored value that is not one of the choices (20, 45, 90) still shows as one more choice. The setup guide still gives a new station 30 minutes. The status report keeps its own least of 15 minutes.
- **Objects are the default** in the Objects form: a new one is an object unless you pick item, and the Kind choice says "Object (recommended)" with the hover text "Objects are recommended on RF; items are not."
- The fill-in digipeater repeats a third-party packet (an iGate putting a message from the internet on the air with `WIDE1-1`): only the path before the `}` counts, as APRS 1.2 says. A packet whose own path has `TCPIP` or `TCPXX` is still not repeated.
- A message from a station on the internet whose name is no radio call (a D-STAR `-L`, an SSID above 15, a name such as `WINLINK`) is shown and acked, and can be answered. Before, it was not recognised as a message, so the sender tried until it gave up.
- A repeated copy of a message to you is acked again only 30 seconds or more after the last ack (was 10): the digipeaters drop a second ack within 30 seconds anyway.
- A message is sent again 32, 64 and 128 seconds after the first attempt (was 30, 60 and 120), so that no retry comes exactly at the end of the digipeaters' 30-second duplicate window.
- The ack of a message numbered `{05}` is `ack05}`, the exact copy of the number, as the reply-ack paper says (was `ack05`).
- The fill-in digipeater sends the frame it heard byte for byte with only the path changed (it rewrote some address bits of the destination and the source), and a packet whose destination differs only in its SSID is a duplicate.
- An ack or a message number followed by blanks or a line end (`ack12  `) is understood, and so is a message whose addressee is not padded to nine characters.
- A Mic-E station whose comment starts with the type code `'` (a tracker without messaging) gets no Message button, unless it has sent a message.
- The type codes of more Mic-E radios no longer show in the comment: the TH-D75's `&` and the two-character codes of current Yaesu, Anytone and other radios and trackers.
- A snow reading with a decimal point (`s1.5`) is read, and so is the radio range of a compressed position.
- Telemetry in the forms of APRS 1.2 is read: `T#MIC` without a comma, signed values with a decimal point, fewer than five values or eight bits, and the compact base-91 telemetry `|ss11|` at the end of a position's comment (which no longer shows in the comment).
- The `!DAO!` precision extension (TH-D74 and TH-D75, APRSdroid) is read: the position is finer and the `!W12!` no longer shows in the comment.
- The answer to `?APRST` and `?PING?` is the header as the specification's example writes it, `OH2RDG>APZNEO,WIDE1*,OH2RCH-2*:`, without `Path=` in front.
- The queries `?APRSO` (your objects and items) and `?APRSM` (your messages to the asker that are not acked) are answered, at most 5 frames, 10 seconds apart.
- The manual and the (i) of the Beacon tab say what PHG means: the antenna height above the average terrain around it, the gain in dBi.

For developers.

- The words of the page are in a catalogue (`ui/src/i18n/`) that a language is a file of; English is the source, and tests hold every language to the same ids and placeholders. `ui/src/protocol/errors.json` lists the codes of the daemon's refusals and their sentences, generated from its source.
- The wire has the station row's new field `heard_path` (the heard path, null for none), the command `query`, the topic `update` and the commands `update_now` and `update_cancel`. `NEOAPRS_INSTALL_KIND` simulates an install kind for development.
- `scripts/update-e2e.py` runs Update now end to end, on Windows and on Linux, in every release run.

## 0.6.5

No new features: the wire between the daemon and the page is structured, the rules are written once, the code, the tests and the stylesheet are tidier, and the documents are readable.

The wire contract.

- An error carries the command it answers, the setting it is about, a stable code and the values its sentence is made of (`cmd`, `key`, `code`, `params`). The page goes by those and no longer reads the daemon's English; the English text stays for the log.
- The radio's state tells the ports it is searching and its latest lines as data (`searching`, `lines` as `{at, text}`). The page parses no sentence of it.
- Weather packets are found by what the parser decoded, not by a pattern in the English summary.
- The rows of every topic are built from the domain objects through their wire models, so a new field is added in one place. A golden-file test holds the JSON of every row kind.

One source of rules.

- The page takes every limit it checks against from the daemon (`LIMITS` in the generated `lists.ts`) and the rules that are code from conformance vectors (`vectors.json`) that the daemon's tests and the page's tests both assert. The settings form and the setup guide share one field check.
- The numbers the program decides (how long things are kept, the station timeout, the keep-alive time) are in `neoaprs/policy.py`, apart from the settings.

Python tidy.

- One `Radio` protocol, one way to build our frame (`our_frame`), one handler for a failed task (`TaskSet` takes a logger), all in `services/common.py` and `tasks.py`. The seeding of the station book moved from the controller to `wiring`.
- The page's server is split: the tab's socket in `web/pagesocket.py`, the choice of the port in `web/listen.py`.
- The write-ahead log is bounded by SQLite's automatic checkpoint and `journal_size_limit`; the minute's checkpoint that was never scheduled is gone.
- Dead code out: `compress_position`, `PrefBook.timeout_for`, `Store.setting_rev`, `MessageLog.highest_msg_id`, `Source.reconnect`, five `clock` helpers and others; stale docstrings corrected.

Tests and flakes.

- One stub TNC and shared rigs for the service tests (`tests/support/stubtnc.py`, `rig.py`). A wait is a condition (`until`), a window in which nothing may happen is named (`idle_for`), and fixed sleeps are gone from the serial, TNC, wiring and safety tests.
- Two flakes explained and fixed (the stop test of the daemon, the reopen test of the serial line). Coverage rose from 96 to 97 % (the alert runner, the db and capture commands, replay on a pseudo-terminal, durable writes, the Qt shell).

CSS.

- `style.css` and `responsive.css` are split by area into `ui/src/styles/` (the built CSS was byte for byte the same at the split). Dead rules are out, rules with the same selector or declarations are merged, and `scripts/css-unused.py` in the stage `ui-lint` fails for a rule of a class that no source file writes.

Page shell.

- `App.vue` went from 312 to 134 lines: it provides one typed daemon context that the panes inject, and the shell's logic lives in `useAppShell` and `useHeardIndex`. Its test is split by tab.
- One compose bar for messages, mail, bulletins and objects; one popup behaviour for the (i), the Route box and the tab menu; one disclosure box; shared symbol button and tab badge. Dead exports out.

Documents.

- The manual was split: `docs/manual/` is for the person who runs NeoAPRS (short paragraphs, plain words, one file for each subject, the secure connection and the other things it lacked included), `docs/development.md` for building and releasing, and `docs/daemon.md` for how the daemon behaves.
- The table of settings is made from the program (`scripts/doc-settings`) and a test fails when it is stale. Other tests hold the manual to short paragraphs, no code names and no version numbers. `CONVENTIONS.md` has the glossary, and the size limits and the layers are each stated once.

Dev loop.

- `scripts/gen-protocol.py` also writes `LIMITS` and the vectors; `scripts/css-unused.py` runs in `ui-lint`; `scripts/doc-settings` keeps the table of settings current.

Small fixes.

- The page's check of a call refuses what the daemon refuses: `NOCALL`, `MYCALL` and calls of an odd shape, not only `N0CALL`.
- The beacon preview rounds a position that is exactly on a half hundredth of a minute the way the daemon does.
- The Messages box scrolls into view on a phone when the keyboard comes up.

## 0.6.0

The page works on a phone and a tablet, settings apply as you change them, messages read like a chat app, email is a plain list, and several station cards open side by side.

The page on a phone, a tablet and a desktop.

- A phone (under 700 px, or held sideways) shows one view at a time: a compact header, the tab bar with a **Map** button first, and the open tab or the map on the whole screen under it, so forms and threads have the full height. A station's card is a bottom sheet you open with a tap or a swipe up and close with its cross or a swipe down; a tap on a row of the Stations tab shows the map with the card; **Pick on the map** shows the map and brings the tab back with the place; the setup guide is the whole screen.
- A tablet (700 to 1100 px) has the map and a 380 to 420 px panel side by side, in both orientations. A desktop is as before, except that a panel you have not dragged is 760 px wide from a 1280 px window (480 px below).
- The page is the height of the window, never scrolls sideways, keeps clear of the notch and the home bar, and on a touch screen every control is at least 40 px high. "The page on a phone, a tablet and a desktop" in the manual.
- The tabs by importance: Messages, Stations, Email, Bulletins, Objects, Beacon, Packets, Settings; a new page opens on Messages. When the tabs do not fit the width of the panel (measured, not a breakpoint) the bar is one button, **☰ Messages**, with the total of the badges, that opens a menu of them all.
- A quieter header and a footer: the header holds the title **NeoAPRS**, a link to the project page, and the badge of messages not seen. The footer under the open tab says "NeoAPRS 0.6.0", **Update to 0.6.1** when there is one, and the radio only when it is not ok ("Radio: not connected", "Radio: silent", ...), as a button to the radio settings.

Settings that apply as you change them.

- The Save and Revert bar is gone from the Settings and the Beacon tab. A tickbox, a list, the port list, the symbol and **Pick on the map** apply at once; a field you type in applies on Enter or when you leave it, never while you type, and only when the page finds it valid (the reason is under the field and the old value stays in force; Esc puts it back). Nothing beside the field changes or moves; a screen reader is told "Saved".
- A toast, "Beacon interval changed · **Undo**", stays for ten seconds and puts the old values back in one step. The changes go to the daemon one at a time; the latitude and longitude, and the TCP host and port, are sent together (one TNC restart).
- Turning off **Allow access from the network** on a page opened from another device asks "This device will lose the page. Turn off?" first; nothing else asks. **Beacon now** and **Send status now** wait only while a change is being saved.
- Settings, radio status: one line, "Last packet 2 min ago", with the port named once.

Messages like a chat app, email kept simple.

- Messages: from 600 px wide the conversations are at the left and the open one at the right; on a narrower tab one fills the tab, with a back arrow to the list. The conversation has a header with the call and a small **Route** button, bubbles (ours at the right), and the box to write in fixed at the bottom. A message counts as seen only while its conversation is open and visible.
- The conversation is the station: the box is the text, "67 left" and Send, with no To field and no New message button; a chat starts from a station's **Message** button, or from a call typed in the filter of the Stations tab (**Message OH2XYZ**). An overheard pair has only the bubbles. Esc deselects the conversation.
- One text to several stations: the page opens a group compose for a list of calls ("Message these 3" on the map), with the recipients as chips and **Send to 3**, which sends one ordinary message to each.
- A station that cannot do messages has no **Message** button on its card (the data type of its latest position says; a station that has sent us a message or an ack always can).
- Email: a mail list, not a chat with EMAIL-2. The oldest mail is first and the newest at the bottom, next to the box to write in (**To**, with the addresses used before as suggestions, **Text**, "N left", **Send**). A mail you sent is "To jane@example.com" with its state in words (Sending, Delivered, Not confirmed, Rejected), what the gateway sent is "From EMAIL-2"; Retry, Cancel and a trash can are on the row, and a click opens it to show the text, the route and the chain. **Check email** at the top asks the gateway for the mail it kept for you. The page no longer has the gateway's shortcuts: it sends to addresses.
- One layout for writing on every tab: the list fills the tab and the box to write in is fixed at its bottom, with the counter and the buttons at its lower right, Cancel left of the primary button (Send, Post, Save). Bulletins: the board is above the box to post; Objects: the form (New or Edit) is at the bottom, with **Pick on the map** at its left.

Station cards side by side.

- Ctrl+click (Cmd+click on a Mac) on a marker or a row of the Stations table adds that station's card, or closes it when it is open; a plain click opens one card as before. The cards stand side by side over the map, **every one the whole card**, with its graphs when it is a weather station; when there is no room the oldest closes (four at the most on a desktop, two on a tablet, one on a phone).
- While two or more weather stations are open every graph is on the same value axis and time span, so the curves can be read against each other.
- **Close all** and **Message these 3** (from two stations that can be messaged) are at the top left of the map; every open card's marker and track are marked, and **Esc** closes all the cards at once. A timed out station stays in the table, last, and a click on it shows it on the map again for as long as its card is open.
- The Stations table is one block, at most 640 px wide and centred in a wide panel; the filter and the tickboxes wrap onto a second line when they do not fit.

A plainer Beacon tab and setup guide.

- The Beacon tab is **Station** (call, Location, symbol), **Beacon**, **Antenna** and **Advanced** (closed) and **Status**. The Beacon group starts with "Last beacon: 2 min ago" and **Beacon now**, then one choice, Off, Every 15 min, Every 30 min or Every 60 min, and the Comment; the Status group starts with the status line and **Send status now**, and its interval is a choice too (Every 30 min, 60 min or 2 hours). Both buttons still ask twice ("Really send?"). A beacon or a status is at least 15 minutes apart (a shorter stored interval is raised to 15, logged), and the daemon's beacon stays Off until you switch it on.
- The Location has a large **Pick on the map** button with the place in force as one line ("60.42945 N, 24.14524 E · KP20le", "Not set"), and the latitude, longitude and locator behind **Enter coordinates**. The setup guide's Position step looks the same, and a new station gets a beacon every 30 minutes in the same save as its call.

Fewer knobs.

- **Keep-alive** is gone from the Settings tab: `tnc/check_sec` is fixed at 60 seconds, still only for the TNC profiles that can be asked (Kenwood, Kantronics).
- The Map group has the **Radius** and one button, **Download map** ("Download 493 MB?" with the real size, then "Download map again" and "Map downloaded 23 Oct"). **Estimate**, **Detail**, **Map data** and **Hide stations after** are off the page: a station leaves the map after 3 hours.
- The (i) of network access and of the alerts speak of any other computer and device, not only a Raspberry Pi in the shack.

For developers.

- `scripts/build-page` builds into a temporary folder and swaps it in with a rename (a test never sees half a page) and runs `npm ci` only when `ui/node_modules` is not what the lockfile says (never through a symlink; `--clean` forces it); the new `scripts/worktree-setup` makes a fresh worktree ready for `scripts/check`; CI runs the two duplication stages; `lists.ts` has one item to a line; `npm run protocol` uses `uv run`; the dead `e2e` marker is gone, and `scripts/check --fast` is still accepted and does nothing.

## 0.5.0

Plainer screens and fewer settings, a fill-in digipeater, a secure connection and an app to install, Bluetooth ports and a Debian package.

A plainer Beacon tab.

- Status: one group, **Status**, with one choice: *off*, *a text of my own* or *the frequency from my radio (rigctld)*, and then only the fields that choice needs (**Text** and **Every** for a text; **Rigctld**, **Text** with `{freq}` and `{mode}`, and **Every** for the radio). A new setting `status/source` keeps the choice; while it is empty it is what the other settings say (the radio while `status/rigctld` is set, else the text while there is one, else off), so an installation keeps doing what it did. Choosing the radio without an address is refused with the reason.
- **Send status now** beside the status at the top of the Beacon tab (the new command `status_now`): sends the status at once, inside the interval and although nothing changed, by the same checks as the timer's (no call set, the TNC, 55 characters with the time) and says why when it cannot; the interval counts from it.
- **Beacon now** and **Send status now** are primary buttons beside the information they act on, one row each at the top of the tab, of one size; both ask once more ("Really send?") and are off while the TNC is not connected or the settings below hold changes that are not saved.
- The symbol is a picture and its name with **Change**, which opens a picker with every symbol of the primary and of the alternate table, the usual ones first, searchable by name (`house`, `car`, `digi`, `wx`). The table and code fields are gone from the Beacon tab, the setup guide (its 12 usual symbols stay on top, **More...** opens the picker) and the Objects form. A symbol made to carry a letter or a digit has a small "Letter or digit on it".
- A small **(i)** beside the fields whose meaning is not plain (the same (i) as the Settings tab's, one component and one mechanism, `tip` in the field list) (comment, the status and its text, the radio, how often, the beacon's interval, the path, the antenna's power, height, gain and direction) opens a short note with an example; Esc, a click outside or moving on closes it.
- The preview of the packet and the status at the bottom of the Beacon tab is a closed disclosure, "Preview" (it says in its title when the values make no packet). The Objects form's map button is **Pick on the map** (was Place), on a row of its own under the latitude and the longitude, which are the same width. In the dark colour scheme a symbol picture has a light chip behind it, so that the dark outlines (bike, car, motorcycle) show.
- Less to fill in: the destination call (`APZNEO`, now a constant of the program that every frame we send carries; a stored `beacon/destination` is ignored), the compressed form and the DAO (the beacon is always the plain uncompressed position; stored `beacon/compressed` and `beacon/dao` are ignored) are no settings any more. The antenna's height, gain and direction show once a power is set; the Status group shows only what its choice needs.
- Beacon tab: **Pick on the map**, a button on a row of its own under the latitude and the longitude: the next click on the map is our station's place, to be saved like any change. Starting the pick ends a "Really send?" that waits, and arming a send ends the pick.

Plainer screens: fewer words and numbers, the rest a click away.

- The station card says what a person asks for: the symbol's picture and name, when it was last heard ("6 min ago", the full time when the mouse rests on it), the position, the distance and bearing, the speed and course (only of a station that moves), the status and the comment, and one line of how its packets reach us ("Reached us via OH2RCH-2", or "direct"). The path as it was sent, the counts of the routes, the best route, when it was first heard and the packets are under **Details**, closed. The timeout field, under Details, reads **Hide from map after** with the usual time as its placeholder ("3 h (usual)"); the close button is 32 by 32 pixels.
- The card is above the markers (the selected marker was drawn over its text on a phone), keeps clear of the map's zoom buttons, and the map moves so that the station you picked is not under the card: a station chosen in the table, or by its marker, lands above the card.
- The Packets tab: a click on a packet tells it in a few facts (who sent it, what kind it is, the position or the text, how it reached us or the path we sent it by, when) with the JSON of the parser under **Raw**; a route breaks between its words and never inside a callsign.
- The Stations table has the symbol, the call, the distance, the bearing as a small arrow (north up; "NE, 47°" is its hover text, the Brg column and its degrees are gone) and **Last heard**, and fits the panel; every row is one line high. A station heard direct has a small green check mark after its call ("Heard direct" as hover text and for a screen reader), on the card too, where the Direct lines are gone. **Last heard** is one time, the newest of anything the station sent, with the full time as hover text; the second age of its position is gone from the table and the card. The other columns (wx, packets, path) are on the card.
- The header shows the state of the radio and nothing of the machine: the CPU share and the memory are in the radio state's hover text. The number of messages not seen is one count in the header, on the handle of the folded panel and in the browser tab's title (the messages and the gateway's mail; new bulletins are not in it), and the header's mail opens the Email tab when all of them are the gateway's. On a phone the header keeps a short **Update** button when a newer version is out.
- The radio state in the header is a button: it opens the Settings tab, where the radio status is.
- The update panel's links use the page's link colour, and it no longer says "this copy: source".
- The tab bar is one row that scrolls sideways when the tabs do not fit, on a phone too (the mouse wheel turns it); the tab on show is no longer bold and wider, so no tab moves when you switch.
- One small delete button everywhere: a trash can, at least 32 by 32 pixels, titled **Delete** ("Delete (kill on the air)" for an object, "Delete (stop sending)" for a bulletin of ours), on the conversations, the bulletins, the objects and the addresses of the Email tab; one cross to close the update panel, the setup guide and the error message. The Objects **Edit** is as big as the other buttons.
- The (i) help opens downward and stays inside the page: on a phone it no longer runs off the right edge, and a click anywhere else closes it.
- The route on the map: a station whose latest packet came back from the internet through an iGate is drawn by its route over the radio, not from the iGate.

Settings that explain themselves.

- The TNC tab is gone: the TNC group of the Settings tab opens with the state of the radio link, one plain line ("Connected to /dev/ttyUSB0, last packet 2 min ago", "Searching for the radio…" with the ports behind **Ports**, "Not connected: the reason") and **Reconnect**, and a closed **Terminal** with the lines of what the TNC saw and did, in your own time and not in UTC. The counters (opened, bytes, frames, keep-alive checks) are no longer on the page; the packet and byte counts are the line's hover title, and the line says "digipeated N" while the digipeater is on and has repeated something.
- Fewer settings, more help on the Settings tab. Packets, weather observations and stations are kept 7 days (enough for the 7-day weather graphs) and the Log group is gone; the daily update check is always on and its switch is gone (**Check now** stays; `NEOAPRS_UPDATE_CHECK=0` still switches the check off for one run); the page's **Port** and **Allowed hosts** are left to `neoaprs db set web/port` and `web/allowed_hosts` (the daemon moves to a free port by itself and says which in the log). What an earlier version stored for `log/keep_days` and `update/check` is not read.
- A small (i) beside the fields that need a word of help, with plain text: the radio type (which to pick for which radio), Port (automatic or chosen; a Bluetooth radio appears after pairing), Speed, Keep-alive, **Allow access from the network** (what it is for, the access key, plain http at home), the access key and the addresses to open, Hide stations after, the map's Radius, Detail and Map data, the alerts (the NeoAPRS computer and this browser), and the update check.
- Settings tab: yes/no settings are tickboxes; the TNC choice is **Radio type**, the TCP KISS fields are **TCP host** and **TCP port**, **Off map after** is **Hide stations after**, the map's **Source** is **Map data**; the first-run guide is opened by a link at the top of the tab, not by a button beside Save; the map files are told as "Detailed map here" and "World map here", the estimate as "Download size", and a download over 200 MB asks "Download 513 MB?" first.
- Pop-ups for a page opened from another computer over plain http (the Raspberry Pi's address): the Settings tab (Notifications, In this browser) no longer says "needs https or localhost". **Enable pop-ups…** opens the steps in the page for the browser in use (Firefox, Chrome, Edge, Brave, Opera; a phone is told plainly), with the host name or the address to copy and a Reload button; Firefox as a Flatpak on KDE has its two `flatpak override` commands in a fold.

Messages, email and bulletins, simpler.

- The number of attempts is no longer chosen. A message to a station is sent at most 4 times, a message to the email gateway `EMAIL-2` at most 2 times (its acks rarely reach you: "sent, not confirmed" after that). The Attempts field is gone from the conversation's header in the Messages tab and from the Email tab, `messages/attempts` is gone from the Settings tab (and with it the Messaging group), and the commands `set_station_attempts` and `clear_station_attempts` are removed from the protocol. A count or a setting that an earlier version stored is ignored; messages already sent keep the number of attempts they were given, and Retry keeps it.
- Messages tab: under a message of ours only the delivery chain of its latest attempt is shown; the "3 attempts" line under it, which repeated the "attempt 3 of 4" above, is gone.
- Messages tab: **Stations** beside To writes one text to several stations. It lists the stations heard in the last day (stations only, those heard direct first) with a filter and a tickbox for each; the ones ticked are chips that a click removes, a call typed in To followed by a space or a comma becomes a chip too. Send makes an ordinary message for each recipient, with its own id, acknowledgement, attempts and conversation; with one recipient nothing changed. The daemon sends the attempts of all messages at least 10 seconds apart, so several messages never go out in a burst.
- The Email tab: "Fetch held mail" and the other buttons are all the same plain button, as Send is, with no small variant.
- Email tab: the shortcut fields are behind a closed **Shortcuts** heading, the placeholders are short, and a mail you sent is shown as "to jane@example.com" over its text, with the gateway's commands in words ("Shortcut me: jane@example.com", "Fetch held mail").
- Messages tab: the path and RF only of a conversation are behind a small **Route** heading, open only when the route was changed from the default; "Show overheard" has an (i); the To box says "Call"; the counter says "67 left" (also in Bulletins and Email, "3 over" when too long). On a phone the open conversation is the only row of the list left, so that the thread has the room.
- Bulletins tab: the kind and the number (a letter for an announcement) have labels.
- Bulletins tab: the kind "Group" is **Bulletin to a group** and its field is **Group name**; a small (i) beside the kind says what a bulletin, a bulletin to a group and a message are, and that particular stations are reached with a message.

A digipeater.

- A fill-in digipeater, off unless switched on (Settings tab, group **Digipeater**, `digi/enabled`; nothing else to set). A packet heard on the radio whose first unused hop is `WIDE1-1` is sent again with our call marked as used in its place (`WIDE1-1,WIDE2-1` becomes `OH2GBA*,WIDE2-1`), and one routed through our own call has that hop marked as used. Never repeated: other hops (`WIDE2-1`...), our own packets, a duplicate within 30 seconds, packets from the internet (`TCPIP`, `TCPXX`, third-party). It sends at once, at most 4 frames in 10 seconds, and only when a call is set and the radio is usable. Each one is a line in the log and is counted in the radio status line ("digipeated N").

A secure connection and an app to install.

- A secure connection (https), off unless switched on: Settings tab, Web page, **Secure connection (https)** (with **Allow access from the network**; `web/https`). NeoAPRS makes its own certificate authority and a certificate of the computer once (in `tls/` of the data folder, renewed by itself) and serves the page, with its socket, over TLS on the port after the plain one. A device other than the computer itself that asks the plain port is sent to the secure one; `localhost` keeps plain http. The authority's certificate is downloaded from `/neoaprs-ca.crt`; a guide under the switch installs it on each device, and the pop-up guide starts with the secure page.
- The page can be installed as an app (Chrome, Edge, Brave, Opera on a computer and on Android) from `localhost` or an `https://` address: it opens in a window of its own with the NeoAPRS icon, and the Settings tab, In this browser, has **Install app** where the browser offers it. A small service worker keeps the page's files and, when the daemon cannot be reached, shows the last shell, which then says "daemon offline"; the shell itself is always asked of the daemon first, so an update is never hidden. The socket, the login and the base map are never touched. Over plain `http://` from another computer browsers allow neither; a phone can still add the page to its home screen as a shortcut. "Install as an app" in the manual.

Bluetooth and a Debian package.

- A Bluetooth radio or TNC that is paired with the computer is a port of its own on Linux: `bt://AA:BB:CC:DD:EE:FF` (or `bt://AA:BB:CC:DD:EE:FF/2` with the RFCOMM channel). NeoAPRS opens the Bluetooth serial link itself, with no `sudo rfcomm bind` and no root, finds the serial channel on the radio (the TH-D74/D75 use 2, Mobilinkd 1; a radio that lists none, or refuses the one it lists, gets channels 1 to 3 in turn, and the log says which connected), and opens the link again when the radio goes out of range or is switched off, like any other port that drops. It has no speed, and the search for the radio never looks at Bluetooth devices.
- The Port choice of the Settings tab and of the setup guide lists the paired Bluetooth devices that have a serial port, by name (`Bluetooth: TH-D74`), after the serial ports. They are read from BlueZ's records (`busctl`, else `bluetoothctl`); no device is connected to for the list.
- The Bluetooth section of the radios document says how to pair once and pick the radio; the old `rfcomm bind` way stays as a fallback. Windows still uses the paired device's *Outgoing* COM port and macOS its `/dev/cu.*` port. The radios guide has entries for the BTech UV-PRO / Vero VR-N76 / Radioddity GA-5WB and the PicoAPRS V4 (both untested: users' reports and the manual). Bluetooth LE (the Mobilinkd TNC4's, the PicoAPRS's own LE mode) is not supported, as before.
- `neoaprs_VERSION_arm64.deb` and `neoaprs_VERSION_amd64.deb` on every release: NeoAPRS with its own Python 3.13 in `/opt/neoaprs` and the command `neoaprs`, for Raspberry Pi OS, Debian 12 and Ubuntu, which have no Python 3.13 of their own; `sudo apt install ./neoaprs_VERSION_arm64.deb`, then, as your own user, `neoaprs service install --linger`. It needs nothing from the system but libc, installs nothing in anyone's home and leaves your data alone; an upgrade replaces the files and restarts a running service. The update panel knows the kind (`deb` in `hello.install`) and gives its download and `apt` steps. Built by `scripts/build-deb`, byte for byte the same each time, and installed and tried with apt on a runner of each architecture by the release workflow.

## 0.4.0

Easier settings and email, a hover card and the route on the map, and updates that explain themselves.

- The list of ports has the other names of each port after it (the `/dev/serial/by-id` names and links of your own udev rules, such as `/dev/brainbox_3`), and is asked for once the daemon is connected, so a page that opens on the Settings tab no longer shows "Not connected to the daemon".
- The setup guide: the step's name is in its title and no longer twice on the page ("Your call", the symbol's "Code"); the position is picked on the map with **Pick on the map** on every screen, a crosshair while the map waits for the click, and a pin that can be dragged; the browser is no longer asked for its place (on a desktop it is mostly a guess).
- The TNC group of the Settings tab names the port once. **Port** is one choice: find automatically, a port the system lists (with Refresh), or Other... for a path or a `socket://` address typed; beside an automatic port the page says `found: PORT` for the port the daemon found last, which is no longer a field of its own. Which ports the search looks at and leaves alone is no longer on the page (the defaults suit nearly everyone; `neoaprs db set` changes them). No setting changed its name, meaning or stored value.
- Updating: the new version in the header opens a panel, "Update to 0.4.0", with a link to what is new and the steps for the way this copy was installed (Windows installer, AppImage, the install line, pip, a clone), the commands each with a copy button and the downloads linked by version. The daemon works out how it was installed and says so in `hello` (`install`: the kind, the AppImage file, whether a service starts it). The manual has an Updating section.
- A page that is open when NeoAPRS is updated loads the new version by itself: the page knows the version it was built for and loads again, once for each version of the daemon, when the daemon says another one (before, only a new protocol did, and only once for the tab). A daemon that serves an older page than itself does not make it loop. The same in the desktop app's window.
- Settings, Update check: a **Check now** button asks the version page at once and says beside it `up to date (0.3.0)`, `0.4.0 available` or why there was no answer; it works with the daily check off. The address of the version page (`update/url`) is no longer in the form; `neoaprs db set update/url` still sets it.
An Email tab that explains itself.

- The Email tab has plain actions instead of the gateway's commands: "Send an email" (the address or a shortcut, the text, and the characters left of the 67 with the address counting), a Mailbox part ("Fetch held mail") and a Shortcuts part ("Name", "Address", "Register", "Email the list", "Remove"). The command each one sends is its hover title. "Email the list" and "Remove" work only for a shortcut that was registered with the gateway before, and stay off until a shortcut is named; "Register" makes one.
- A mail whose ack never came back is "sent twice, not confirmed" with a hollow check, not failed: the gateway's acks reach a station only when an iGate puts them on the air, so a mail that went through often looks failed. What the gateway itself sends is marked "EMAIL-2 answers" in the thread.
- The gateway's commands and a new shortcut give `EMAIL-2` its count of 2 attempts the first time, as mail does, so a first "Email the list" is not sent six times.
- The manual's Email section says what the gateway is, that an iGate must be in reach, what a shortcut is and how it is made (by a message, not on a web page), and what each action sends.
- The map download no longer hangs. A download of which neither the percent nor the size of the half-made file has moved for 2 minutes is ended and begun again from the start, three tries in all, and the Settings tab says so ("no progress: trying again (2 of 3)"); after the last try the job ends with "the map server is too slow now; try again later" and the map that was there stays. The progress line shows the size downloaded so far next to the percent ("Map of the area 49% · 340 MB"), so that a slow download is seen to move, and so does `neoaprs map`. The pmtiles program is run with eight download threads instead of four.
- A lighter station card: it keeps what is known of the station, its "Off map after" timeout and the Message and Forget buttons. The path (with its suggested chip), RF only and Attempts are set in the header of the station's conversation in the Messages tab, which the Message button opens. A row with nothing to say is left out: no Course, Speed or Altitude for a house, no Status or Comment when there is none, and no row whose value would be a dash.
- Map: a mouse resting on a station's marker shows a small card after a quarter of a second with the main facts (call and symbol, when it was last heard, status, comment, distance and bearing from us, the temperature of a weather station, "heard direct" or the route it came by). A tap on a touch screen opens the station as before.
- Map: the station you pick has the route its packets come by drawn to our own station, through each digipeater that has a position (with a dot and its call), and, when the route most of its packets came by is another one, that route dashed and fainter. Nothing is drawn for a station heard direct.

## 0.3.0

Alerts in the browser, for a NeoAPRS that runs on another computer, and a Notifications group in the settings.

- `neoaprs doctor` warns when Firefox is a Flatpak on KDE and its web pop-ups can go missing (the desktop portal accepts them and shows none), and prints the two `flatpak override` commands that cure it. It reads the overrides and changes nothing.
- Alerts in the page: a message to us now alerts in the browser the page is open in, which is what a NeoAPRS on a Raspberry Pi needs (the alert command runs on the Pi). A notification where the browser allows one (click it to open the conversation), else a short chime and an alert in the browser tab (the title alternates with "✉ CALL" and the icon gets a dot while the page is in the background). Once for each new message, none for a bulletin, an overheard or an own message, or when the page reconnects. The Settings tab has a group Notifications for everything about being alerted: the daemon's own alert (Alert and Command, with its Test button) under "On the NeoAPRS computer", and under "In this browser" one choice, "Alert for a new message" (off, sound, sound and pop-up, pop-up only; sound and pop-up in a page opened from another device where the browser allows pop-ups, off on the computer itself, where the alert command already notifies), kept in the browser, with Test sound and Test pop-up that each say what happened (played, pop-up sent, pop-up blocked, sound locked: click the page once). A pop-up option is disabled, with the reason, where the browser cannot show one, and the permission is asked only when one is chosen. The manual says what to do when pop-ups do not appear. The manual tells how to let the browser show notifications for an address on the network, and how to push the alert to a phone with ntfy when no page is open.

## 0.2.0

Objects and bulletins of your own, and an update check.

- Objects and items of your own: an Objects tab to make, change and kill them, placed by a click on the map or by dragging their marker, shown on the map as ours. They go out on the specification's decay schedule up to the net cycle time of their path, a kill is sent three times, and a copy that is heard back makes no second object.
- Posting to the message board: a small box on the Bulletins tab for a bulletin, an announcement or a group bulletin, sent a few times early and then at a long interval (a bulletin for 4 hours, an announcement for 3 days), shown on the board as ours with an x that stops it.
- Both obey the transmit interlock (nothing without a call, nothing while the radio is silent), keep their schedule across a restart, and are paced: never within a minute of the last packet of the same object, never a burst.
- Update check: once a day (the first a minute after the start) the daemon asks `https://oh2gba.eu/neoaprs/version.php` which version is the latest, sending its version and the kind of system (`windows`, `macos`, `linux`, `linux-appimage`, `linux-arm`) and nothing else. A newer version is shown small in the page's header after the version number, as a link to the project page. Switch it off with the settings `update/check` (Settings tab, Update check), or `NEOAPRS_UPDATE_CHECK=0` for one run; `update/url` is the address of the page. The page's source is `server/version.php`.

## 0.1.0

The first release.

- A map of the stations you hear (OpenStreetMap data cut to your area with the pmtiles tool, a world map under it), with APRS symbols, trails, a Stations table, station cards and the packet log.
- Messages with acks, reply-acks and retries, the route of each message, a path, a timeout and an attempts count for each station, alerts on the desktop, bulletins and group messages, queries (`?APRSP`, `?APRSS`, `?APRSD`, `?APRST`, `?APRS?`), and email through the APRS gateway.
- The beacon (PHG, DAO, compressed form), the status report from a Hamlib rigctld or a text, and a transmit interlock: nothing is sent until a call is set.
- Weather stations with readings and 24 hour and 7 day graphs.
- Radios and TNCs: Kenwood TH-D7, TM-D700, TS-2000 and TNC-2 clones, TM-D710 and TH-D72, TH-D74 and TH-D75, Mobilinkd TNC3 and TNC4, NinoTNC, TNC-Pi, TNC-X, Kantronics KPC-3+, and any radio with a sound card through Direwolf or a soundmodem (KISS over TCP). A keep-alive check notices a radio that is switched off and finds it again.
- The desktop app: the page in a window with a tray icon, on Windows (WebView2) and on Linux and macOS (Qt), as an optional extra.
- The search for the radio leaves development boards alone (ESP32, Arduino, Pico and other boards, debug probes), whose USB console resets the chip when the port is opened; a port chosen by name is always opened.
- A setup guide for the call, the position, the symbol, the radio and the map; `neoaprs doctor` says what keeps the radio from working.
- `neoaprs replay` plays a capture as a TNC, to try NeoAPRS without a radio.
- Network access: one switch in the Settings (Web page, Allow access from the network) opens the page to other devices on the network with no restart, behind an access key that is shown in the Settings; this computer is never asked for it.
- A SQLite database for everything NeoAPRS keeps, with migrations and a backup copy before each one.
- Downloads: the Windows installer `NeoAPRS-Setup-0.1.0.exe`, the Linux AppImage `NeoAPRS-0.1.0-x86_64.AppImage`, the wheel and sdist, and `install.sh` for Linux, macOS and the Raspberry Pi, with `SHA256SUMS` and build provenance. `neoaprs service install` starts it at login (systemd, the Run key of Windows, launchd).
