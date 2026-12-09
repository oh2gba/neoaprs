"""Every setting the page does not show is on one list here with its reason, and a setting that can
stop something the page offers is never on it: it stays reachable on the page, or a migration resets
it when its control is removed (CONVENTIONS.md, "Removing a control from the page").
"""

import re

from neoaprs.config import SETTINGS
from neoaprs.configradios import FLAT_HOMES
from neoaprs.radiotypes import TYPES
from tests.conftest import ROOT

# (radio, its column or own key) -> the key of before that is its view in Config
# (configradios.FLAT_HOMES)
KEY_OF_BEFORE = {FLAT_HOMES[s.attr]: s.key for s in SETTINGS if s.attr in FLAT_HOMES}

SETTINGS_TS = ROOT / "ui" / "src" / "lib" / "settings.ts"

# What the page leaves to `neoaprs db set`, each with why it blocks nothing. A new entry needs its
# reason here and its place in NOT_ON_THE_PAGE of ui/src/lib/settings.ts.
NOT_ON_THE_PAGE = {
    "update/url": "where the daily check asks; the check is always on and a wrong address only shows no newer version",
    "serial/pattern": "which ports the search for the radio looks at; a port that is named works whatever it says",
    "serial/skip": "which ports the search leaves alone; a port that is named works whatever it says",
    "web/port": "the page's own port; the daemon moves to a free one and says which in the log",
    "web/allowed_hosts": "the host names the page answers to; the default suits nearly everyone and the log says a refusal",
    "web/proxy": "a reverse proxy on this computer; only who set one up needs it, and the refusal names the setting",
    "igate/server": "the APRS-IS server of the Internet switch; a wrong one only leaves the switch connecting, which the page says",
    "igate/password": "a passcode set by hand in place of the one worked out from the call; its absence never blocks anything",
    "map/maxzoom": "the detail of the detailed map; any value works",
    "map/source": "where the detailed map is made from; a wrong one makes the download say so",
}

# What stops something the page offers when it is changed: each has its control on the page.
BLOCKERS = (
    "station/transmit",
    "station/call",
    "beacon/interval_min",
    "status/source",
    "digi/enabled",
    "igate/enabled",
    "igate/gate",
    "igate/show_gated",
    "messages/alert",
    "tnc/profile",
    "serial/port",
    "tcp/host",
    "tcp/port",
    "web/network",
)

MESSAGE = "a setting that can block a feature must stay reachable on the page, or a migration must reset it when its control is removed"


def page_leaves_out() -> set[str]:
    text = SETTINGS_TS.read_text(encoding="utf-8")
    block = re.search(r"const NOT_ON_THE_PAGE: readonly string\[\] = \[(.*?)\];", text, re.S)
    assert block, "ui/src/lib/settings.ts lost NOT_ON_THE_PAGE"
    return set(re.findall(r'"([a-z_]+/[a-z_]+)"', block.group(1)))


def test_the_settings_the_page_leaves_out_are_the_ones_listed_here_each_with_its_reason() -> None:
    assert page_leaves_out() == set(NOT_ON_THE_PAGE), (
        "ui/src/lib/settings.ts (NOT_ON_THE_PAGE) and tests/test_settings_reachable.py must list the same settings"
    )
    assert all(reason.strip() for reason in NOT_ON_THE_PAGE.values())
    keys = {s.key for s in SETTINGS}
    assert set(NOT_ON_THE_PAGE) <= keys, "a listed setting is gone from neoaprs/config.py"


def test_a_setting_that_can_block_a_feature_is_not_left_off_the_page() -> None:
    keys = {s.key for s in SETTINGS}
    assert set(BLOCKERS) <= keys
    left_out = sorted(set(BLOCKERS) & (set(NOT_ON_THE_PAGE) | page_leaves_out()))
    assert not left_out, f"{MESSAGE}: {left_out}"


# ---- a radio's own settings, from the types' field lists

# The fields of a radio that no flat key shows, each with why its absence from the page blocks
# nothing.
NOT_YET_ON_THE_PAGE = {
    "beacon": "a radio's own Send on tick: every radio that is on sends the beacon in this version, whatever it says",
    "status": "a radio's own tick of the status's Send on (My station, with no flat key): unticked by default, the status goes on the radios ticked",
    "ask": "a radio's own tick of Ask around's Send on (Nearby, with no flat key): unticked by default, the query goes on the radios ticked",
    "local_info": "a radio's own tick of Local info's Send on (Objects, with no flat key): unticked by default, the request goes on the radios ticked",
    "tx_card": "the sound card's own playback level, the Transmit level row's slider where the card has that control (with no flat key): empty by default, the card stays as the system has it",
    "psk_report": "a Mercury radio's own Enable of PSK Reporter, in its box of PSK Reporter (with no flat key): unticked by default, nothing is reported",
    "dial": "a radio's own frequency, last chosen on its mark or in its box of PSK Reporter (with no flat key): empty by default, nothing is reported",
    "rig": "a radio's own control (with no flat key), which the page offers from 0.32.0 on: empty by default, the radio has none and works as before",
    "rig_port": "a radio's own CAT port, with a radio model as the control only (with no flat key): empty by default",
    "rig_speed": "a radio's own CAT port's speed (with no flat key): empty by default, the model's own",
    "rig_mode": "the mode a radio's control sets with each frequency chosen (with no flat key): empty by default, the radio's mode is left alone",
    "timetable": "a radio's own timetable of frequencies, its Timetable fold in the radio's box (with no flat key): empty by default, the frequency stays as chosen",
    "timetable_on": "whether a radio follows its timetable, the Timetable line of the menu on its frequency mark, unticked by a frequency chosen by hand (with no flat key): followed by default, which with no timetable does nothing",
    "on_hf": "a TNC's band, chosen with its type under Packet, HF in Add radio and Radio type (with no flat key): false by default; true, the radio sends less often and repeats as a fill-in, which blocks nothing the page offers",
    "rx_card": "the sound card's own capture level, the Receive level row's slider where the card has that control (with no flat key): empty by default, the card stays as the system has it",
    "power_w": "a radio's own power, its line of the Antenna fold on My station (with no flat key): empty by default, its beacon carries no PHG",
    "antenna_height_m": "a radio's own antenna height, its line of the Antenna fold (with no flat key): only in the PHG of its beacon",
    "antenna_gain_db": "a radio's own antenna gain, its line of the Antenna fold (with no flat key): only in the PHG of its beacon",
    "antenna_direction": "a radio's own antenna direction, its line of the Antenna fold (with no flat key): only in the PHG of its beacon",
}

# The fields that stop something the page offers when they are changed: each is on the page (through
# its flat key until the page names a radio).
RADIO_BLOCKERS = ("port", "tcp_host", "tcp_port", "digipeat", "sound_card", "keying")


def field_keys() -> set[str]:
    return {f.key for t in TYPES for f in t.fields}


def on_the_page(key: str) -> bool:
    """Whether a radio's field is on the page: the flat key that is its view, for some radio, is a
    setting the page shows."""
    return any(
        own == key and flat not in page_leaves_out() and flat not in NOT_ON_THE_PAGE
        for (_, own), flat in KEY_OF_BEFORE.items()
    )


def test_every_field_of_every_type_is_on_the_page_or_listed_here_with_its_reason() -> None:
    keys = field_keys()
    assert set(NOT_YET_ON_THE_PAGE) <= keys and all(reason.strip() for reason in NOT_YET_ON_THE_PAGE.values()), (
        "a listed field is gone from the types"
    )
    assert sorted(key for key in keys if not on_the_page(key) and key not in NOT_YET_ON_THE_PAGE) == [], (
        "a field of a type that the page cannot reach: give it its control, or its reason here"
    )
    assert not [key for key in NOT_YET_ON_THE_PAGE if on_the_page(key)], (
        "a field that the page shows is not to be listed"
    )


def test_a_field_that_can_block_a_feature_is_on_the_page() -> None:
    assert set(RADIO_BLOCKERS) <= field_keys()
    assert [key for key in RADIO_BLOCKERS if not on_the_page(key)] == [], MESSAGE
