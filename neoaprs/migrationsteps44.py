"""Migration 44: the digipeater of a slow radio (Mercury, LoRa, Packet on HF) is on or off; Wide is Packet's.

A released step is never edited, nor are the constants it uses. It reads only the database."""
import logging
import sqlite3

log = logging.getLogger(__name__)

_TRUE44 = ("1", "true", "yes", "on")                    # what a stored true is
_SLOW_KINDS44 = ("hf", "lora")
_SLOW_TYPES44 = ("direwolf-300",)


def _v44(db: sqlite3.Connection) -> None:
    """A `digipeat` row of `wide` becomes `fillin` on a radio of the kind hf or lora, of the type direwolf-300, or with its `on_hf` row true: those repeat as a fill-in or not at all. Every
    other row is left as it is. One INFO line in the log says how many radios changed."""
    rows = db.execute("SELECT r.id, r.kind, r.type, s.value FROM radio r JOIN radio_setting s ON s.radio_id = r.id AND s.key = 'digipeat'").fetchall()
    on_hf = {radio for radio, value in db.execute("SELECT radio_id, value FROM radio_setting WHERE key = 'on_hf'") if str(value).strip().lower() in _TRUE44}
    changed = 0
    for radio, kind, type, value in rows:
        if str(value).strip().lower() != "wide" or not (kind in _SLOW_KINDS44 or type in _SLOW_TYPES44 or radio in on_hf):
            continue
        db.execute("UPDATE radio_setting SET value = 'fillin', rev = rev + 1 WHERE radio_id = ? AND key = 'digipeat'", (radio,))
        changed += 1
    if changed:
        log.info("the digipeater of %d slow radio(s) is on as a fill-in, as Wide is Packet's alone", changed)
