"""What the program keeps and for how long: fixed numbers that are not settings."""

# packets, weather observations and stations are kept this long (the weather graphs reach back 7
# days)
LOG_KEEP_DAYS = 7
# packets from APRS-IS are the bulk of what a station with internet stations on keeps (five a
# second at 743 bytes a row with indexes: seven days would be 2 GB on a Raspberry Pi's card, and
# the file has no other bound); two days is what the map and the stations' tracks need
INTERNET_KEEP_DAYS = 2
# the prune cuts from the clock only while it is no further ahead than this of the newest stored packet
# plus the time the daemon has run (a clock a year ahead would delete the whole log) ...
PRUNE_CLOCK_AHEAD_HOURS = 24
# ... or once it has stayed so far ahead for this long
PRUNE_CLOCK_TRUST_HOURS = 12
# the message board keeps at most this many entries of one sender and this many in all, the least recently
# heard let go first, and lets go of an entry not heard for this many days
BOARD_PER_SENDER = 20
BOARD_MAX = 500
BOARD_KEEP_DAYS = 30
# seconds of nothing on the line before the keep-alive asks a TNC that can be asked (Kenwood and
# Kantronics profiles) whether the radio is there: a check deafens the TNC for a few seconds, and
# after one quiet minute it kept falling on the next beacon of a station that sends one a minute
TNC_CHECK_SEC = 600
# each quiet period is longer by a random share of it, up to this, so checks never keep step with
# beacons
TNC_CHECK_JITTER = 0.2
# the automatic path of a message follows the way a station's packets reached us only if they came
# that way this recently (minutes) ...
HEARD_PATH_WINDOW_MIN = 60
# ... and at least this many within the window (a single packet is luck)
HEARD_PATH_MIN_PACKETS = 2
# a route of more digipeaters than this is too long a path to repeat
HEARD_PATH_MAX_DIGIPEATERS = 3
# attempts 1 to this many of a message go by the heard path, later ones by `beacon/path`
HEARD_PATH_ATTEMPTS = 2
# a message to a station goes on the radio it was heard on most recently within this many hours, a
# local kind (FM, LoRa) before HF when both heard it (neoaprs/messagerule.py)
MESSAGE_RADIO_RECENT_HOURS = 6

# The ALOHA circle (aprs.org/aloha/ALOHAcir.txt): the radius within which the stations heard fill
# the 1200 baud channel, about 60 packets a minute; the circle ends where they add up to this
ALOHA_PACKETS = 1800
# a station counts when heard this recently (not 30 minutes: that would miss a 30-minute beacon)
ALOHA_WINDOW_MIN = 60
ALOHA_WEIGHT_MOVING = 15  # packets in 30 minutes of a mobile station in motion ...
ALOHA_WEIGHT_MOBILE = 7  # ... of any other mobile station
ALOHA_WEIGHT_WEATHER = 6  # ... of a weather station
ALOHA_WEIGHT_DIGI = 3  # ... of a digipeater
ALOHA_WEIGHT_HOME = 2  # ... of a home station (any other)
# a mobile station faster than this is in motion (a parked GPS drifts a few km/h)
ALOHA_MOVING_KMH = 5.0
ALOHA_EVERY_SEC = 60.0  # the circle is recomputed this often

# a packet heard again within this long with the same source, destination and information is a
# duplicate that a digipeater and an iGate drop (WB2OSZ's digipeater algorithm: 28 to 30 s);
# messages wait longer before resending, and an ack is not repeated within it
DIGI_DUPLICATE_SEC = 30.0

# a GPS fix older than this is not used: a mobile station sends no beacon on it (never the home
# position instead), and the page is told the fix is stale
GPS_STALE_SEC = 120
# our own row on the map follows the GPS at most this often ...
GPS_PLACE_EVERY_SEC = 5.0
# ... and only after we moved at least this far from where it was put
GPS_PLACE_MOVED_M = 10.0

# What the digipeater and the gateways send on of one station, per radio they send on (the filters of
# services/repeatfilter.py; docs/design-notes.md says where each number comes from). A position goes
# on at most every 2 minutes on a fast radio, every 5 on a slow one ...
REPEAT_POSITION_SEC = 120
REPEAT_POSITION_SLOW_SEC = 300
# ... and one that moved less than this goes on only once this long has passed
REPEAT_MOVED_M = 100
REPEAT_STILL_SEC = 900
# one weather report, status, telemetry, and object or item of each name, in this long
REPEAT_KIND_SEC = 900
# a token bucket per station: this many frames at once, one more every so many seconds; messages,
# acks and bulletins have their own, larger one
REPEAT_BUCKET = 10
REPEAT_BUCKET_EVERY_SEC = 30
REPEAT_MESSAGE_BUCKET = 30
REPEAT_MESSAGE_BUCKET_EVERY_SEC = 10
# a station's answer to a directed query, and its next position after a message of it, go on whatever
# the time rules say if they come within this long
REPEAT_FOLLOW_SEC = 900
# the acks a radio sends to messages and queries for us: a token bucket per radio, this many at once and
# one more every so many seconds; a slow radio's (HF, LoRa) is far smaller, as each ack holds the
# channel for seconds. The last ACK_RESERVE are only for a station we wrote to; an ack over the budget is
# not sent (its sender sends the message again)
ACK_BUCKET = 10
ACK_BUCKET_EVERY_SEC = 6
ACK_SLOW_BUCKET = 5
ACK_SLOW_BUCKET_EVERY_SEC = 20
ACK_RESERVE = 1
# the ack of a message that came through a digipeater or from an iGate waits while further copies of it
# may be on the air (other digipeaters and iGates send theirs within a few seconds), so that it does not
# go out over them and is lost: this long after the latest copy ...
ACK_SETTLE_SEC = 4.0
# ... plus a random part up to this, so that acks do not keep step with the copies of other stations ...
ACK_SETTLE_RANDOM_SEC = 2.0
# ... and never longer than this after the first copy: the sender's first retry comes about 30 s after
ACK_SETTLE_MAX_SEC = 10.0
# a WIDEn-N asking more hops than this is sent on once with our call and used up (trapped)
WIDE_HOPS_MAX = 3
# AX.25 carries eight digipeater addresses
PATH_ENTRIES_MAX = 8
# a fast radio's Fill-in waits this long and drops a packet another station repeated meanwhile
FILL_IN_WAIT_SEC = 5.0
