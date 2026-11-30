# NeoAPRS Masterclass

A series of short slide decks that explain APRS to radio amateurs. Each deck is one self-contained HTML file: inline SVG, a little JavaScript, no library and no network. Open the file in a browser; the round buttons and the arrow keys change page, and every page animates by itself.

## Decks

| Folder | Deck | State |
|---|---|---|
| `01-basics/` | The basics of APRS: what it is, where it happens, the APRS packet as five coloured boxes, a deep dive into each box | Made (55 pages) |
| `02-internet-side/` | IGates, APRS-IS, how a station ends up on a map, `qAR`, `RFONLY` and `NOGATE` | To make |
| `03-messaging/` | The addressee in the information field, acknowledgement and repeats, bulletins, a message to `EMAIL` | To make |
| `04-under-the-hood/` | APRS on AX.25: the frame (flags, control field, protocol ID, checksum), the layers, the modem | To make |

Candidates, not yet decided: the PATH in practice (which one to choose, how often to send); objects, telemetry and Mic-E.

`parked/layers-page.html` is the page about the APRS, AX.25 and modem layers. It was taken out of the first deck and belongs in `04-under-the-hood/`. It needs the deck's styles (`.pkt`, `.pkt-t`, `.step`, `.c1` to `.c5`).

Still open for deck 1: the translations (the text table at the top of the script is ready for them) and putting it on neo.oh2gba.eu.

## Rules for every deck

- The protocol's own words, checked against the documents each time, never from memory: the APRS Protocol Reference (with WB2OSZ's notes), *Understanding APRS Packets* and the *APRS Digipeater Algorithm*. Fetch them again when needed.
- "APRS packet" is the whole thing; "message" is only one data type. PATH is written in capitals.
- Very little text. Every page moves by itself when it opens.
- Made-up calls only, with a Q prefix: `Q1ABC-9` (you), `Q2DIG-2` and `Q5DIG-3` (digipeaters), `Q4HOM` (another station), `APZNEO` as the destination.
- Colours come from the CSS variables at the top of the file. The five box colours are the same in every deck: source blue, destination orange, PATH green, data type purple, information field red.
- Keep each deck under about 500 kB so that the Browser pane of the Claude desktop app can open it.

## How a deck works

- Each page is a `<section class="slide" data-slide hidden>`. `open(n)` shows page `n` (0-based) and restarts its animation.
- A part that fades in is `<g class="step" data-at="N">` and appears at 300 ms + 1500 ms × N. `data-hl` lights part of the large text.
- Texts live in the `STR` table (`data-t="key"`), so a deck can be translated by adding a block per language; calls, paths and packets are data and stay in the pages.
- The five boxes carry `data-blk`; when a page opens, a box glides from where it was on the page before. A box with `data-go` opens its deep dive when clicked.
- The travelling packets are driven by `travelPage({...})`: a list of parts, each with its duration, start and end station, the text on the packet and a note under it.
- The drawing area of every page is `viewBox="0 0 860 400"`.
