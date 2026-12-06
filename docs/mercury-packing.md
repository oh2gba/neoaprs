# Packed frames on the Mercury radio

A Mercury frame carries 123 bytes (`neoaprs/mercury.py`). Only NeoAPRS speaks APRS on Mercury, so a packet
that does not fit as plain AX.25 is packed (`neoaprs/airpack.py`), and two waiting packets may share one
frame. A station that passes a packet from Mercury to a Packet radio or the Internet unpacks it: plain APRS
leaves, with the reserved bits of each address as the standard has them.

When a frame is packed:

1. A packet that fits plain goes plain, as it is.
2. Else it is packed.
3. Else (never a message: a 67-character message fits with eight digipeaters) the oldest used calls of its
   path are dropped, as few as needed, and the field that now follows the cut is marked.
4. Else it is not sent, and counted in the Repeating tab.
5. When the radio's door lets a frame go and another packet waits that fits beside it packed, both go in
   one packed frame.

## The frame

| byte | bits | meaning |
|---|---|---|
| 0 | bit 0 | 1: a packed frame (always 0 in plain AX.25) |
| | bits 1-3 | packing version, 1 |
| | bits 4-5 | packets in the frame, minus one |
| | bits 6-7 | spare, 0 |
| then, per packet | 1 byte | the length of the packed packet (1-255) |
| | n bytes | the packed packet |

The first byte is below 0x40: read as plain AX.25 its character (the byte shifted right) is below a space,
which no address has, so an older NeoAPRS drops the frame as damaged (proved against the reader of
f69cebe5 in `tests/test_airpack_old_reader.py`). A frame with a version or spare bit this NeoAPRS does not
know is dropped as damaged too.

## A packed packet

In this order:

| part | bytes | when |
|---|---|---|
| kind byte | 1 | always |
| destination | 5 (call) | unless it is NeoAPRS's tocall `APZNEO` with SSID 0 |
| source | 5 (call) | always |
| each digipeater | 5 (call) | until a call has its last bit |
| control, PID | 1 or 2 | only for a frame that is not control 0x03, PID 0xF0 (the PID only where AX.25 has one) |
| addressee | 5 (call) | a message |
| number | 2 or 3 | a message with a number packed |
| text | the rest | always (may be empty) |

The kind byte:

| bits | meaning |
|---|---|
| 0-1 | text coding: 0 raw bytes, 1 guaranteed, 2 table; 3 unknown |
| 2-3 | 0 plain information field, 1 message, 2 message with a 2-byte number, 3 message with a 3-byte number |
| 4 | the destination is `APZNEO` and is left out |
| 5 | control and PID follow the calls |
| 6-7 | spare, 0 |

A call: four bytes, the six characters (padded with spaces) as a number in base 40, first character
lowest, big-endian; the characters are space, A-Z, 0-9, `/`, `#`, `_`. A call with any other character is
`FF FF FF FF`, a byte with its length and its characters. Then one byte:

| bits | meaning |
|---|---|
| 0-3 | SSID |
| 4 | has been repeated (a digipeater) |
| 5 | cut before me: the path was shortened before this field (on the source when nothing follows the cut) |
| 6 | last: no digipeater follows |
| 7 | spare, 0 |

A message is an information field `:` + nine characters + `:` whose addressee is a call that is written
back to the same nine characters (`OH2GBA-7`, `BLN1`, `EMAIL-2`). Its text is the rest. A trailing `{id`,
`{id}` or `{id}AA` with one or two characters of 0-9 A-Z in `id` and `AA` is the number: `id` and `AA` are
indexes `i` and `a` (one character: its place in 0-9A-Z; two: 36 + 36 x first + second), the reply part
`r` is 0 (none), 1 (`}`) or 2 + `a`, and the number is `r x 1332 + i`, in 2 bytes when below 65536, else 3.
Any other number stays in the text.

The text is coded the shortest of three ways, so it never grows:

- raw: the bytes as they are;
- guaranteed: printable ASCII (0x20-0x7E) as one bijective base-95 number, first character lowest,
  big-endian in as few bytes as it needs (about 6.6 bits a character, an empty text 0 bytes);
- table: UTF-8 text by the built-in table of letter pairs (`neoaprs/packtable.json`) and an arithmetic
  coder of 32 bits. Each character is coded by what followed the character before it in the samples
  (method C escape), else by the characters alone (escape count 1), else as its code point out of
  0x110000; an end symbol closes the text. The coder's last bits are `01` or `10`; trailing zero bytes are
  left out (the reader reads zeros after the end).

The table is made by `scripts/pack-table` from the sample lines in `scripts/packtable-samples.txt` (ten
languages, technical lines, Russian and Japanese, written for the compression study of 4 December 2026); a
test proves the built-in table is the script's output. The packing version goes up when the table changes.

## Worked sizes

From `OH2GBA-7` to `OH2XYZ-9`, tocall `APZNEO`, the frame's bytes with its first byte and the packet's
length byte:

| packet | plain | packed | text coding |
|---|---|---|---|
| message, 67 characters of English, no digipeater | 96 | 50 | table |
| message, 67 characters of English, 2 digipeaters | 110 | 60 | table |
| message, 67 characters of English, 8 digipeaters | 152 | 90 | table |
| message, 67 characters of no pattern, `{A7}B3`, no digipeater | 98 | 70 | guaranteed |
| message, 67 characters of no pattern, `{A7}B3`, 2 digipeaters | 112 | 80 | guaranteed |
| message, 67 characters of no pattern, `{A7}B3`, 8 digipeaters | 154 | 110 | guaranteed |
| ack, no digipeater | 32 | 17 | guaranteed |
| ack, 2 digipeaters | 46 | 27 | guaranteed |
| position beacon, PHG and a 37-character comment, no digipeater | 80 | 46 | table |
| the same with 8 digipeaters | 136 | 86 | table |
| status of 55 characters, 8 digipeaters | 141 | 91 | table |
| Mic-E position (its own destination), 1 digipeater | 38 | 30 | guaranteed |
| two in one: ack and a 67-character message, 2 digipeaters | | 76 | |
| two in one: ack and a 67-character message, 8 digipeaters | | 106 | |
| two in one: beacon and a 67-character message, no digipeater | | 95 | |

The plain sizes over 123 bytes do not go plain. The table's sizes are for typical text and are not
guaranteed; the guaranteed rows are the worst a message can be.
