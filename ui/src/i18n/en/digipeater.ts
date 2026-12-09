// The Repeating tab: the gateway (its two lists of radios), and the list of what was repeated or
// passed, also a card on the map.
export const digipeater = {
  "digipeater.gateway.title": "Gateway",
  "digipeater.state.off": "off",
  "digipeater.gateway.radios": "Radios",
  "digipeater.gateway.none": "None",
  "digipeater.gateways.first": "First radio",
  "digipeater.gateways.second": "Second radio",
  "digipeater.wide.caution": "Wide is meant for a station with a very good range: a high antenna and a wide view.",
  "digipeater.wide.keep": "Keep Wide",
  "digipeater.wide.back": "Back to Fill-in",
  "digipeater.explain.digipeater.title": "The digipeater",
  "digipeater.explain.digipeater.line1":
    "A digipeater hears a packet and sends it on, so it reaches stations further away.",
  "digipeater.explain.digipeater.line2":
    "It sends a packet on once, and only when the packet's path asks for a digipeater.",
  "digipeater.explain.digipeater.picture":
    "Q1ABC sends with WIDE1-1; your station {call} hears it and sends it on to Q1CLB further away.",
  "digipeater.log.title": "Repeated and passed",
  "digipeater.log.card_label": "Repeated and passed card",
  "digipeater.log.empty": "Nothing repeated or passed yet.",
  "digipeater.log.time": "Time",
  "digipeater.log.source": "Station",
  "digipeater.log.what": "Kind",
  "digipeater.log.radios": "Radios",
  "digipeater.log.radios_value": "{heard} → {sent}",
  "digipeater.log.radios_gateway": "{heard} → {gateway} → {sent}",
  "digipeater.what.ack": "Ack",
  "digipeater.what.reject": "Reject",
  "digipeater.what.bulletin": "Bulletin",
  "digipeater.log.path_in": "Path heard",
  "digipeater.log.path_out": "Path sent",
  "digipeater.reason.trapped": "Its path asked for {hops} hops: repeated once, with no hops left for the next station",
  "digipeater.reason.internet": "Not sent on: it came from the Internet",
  "digipeater.reason.duplicate": "Not sent on: the same packet was heard or sent {sec} s ago",
  "digipeater.reason.position_soon": "Not sent on: its position was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.position_still":
    "Not sent on: it moved less than {distance}, and its position was sent on {minutes} min ago (one every {every} min while it stands still)",
  "digipeater.reason.kind_soon_weather":
    "Not sent on: its weather report was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.kind_soon_status": "Not sent on: its status was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.kind_soon_telemetry":
    "Not sent on: its telemetry was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.kind_soon_object":
    "Not sent on: this object was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.kind_soon_item": "Not sent on: this item was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.kind_soon_other":
    "Not sent on: a packet of this kind from it was sent on {minutes} min ago (one every {every} min)",
  "digipeater.reason.not_sent": "Not sent on",
  "digipeater.reason.station_full": "Not sent on: enough packets of {call} were sent on for now",
  "digipeater.reason.unreadable": "Not sent on: it could not be read",
  "digipeater.reason.query": "Not sent on: it is a query",
  "digipeater.reason.for_us": "Not sent on: the message was for this station",
  "digipeater.reason.burst": "Not sent on: the radio had just sent several packets in a row",
  "digipeater.reason.budget": "Not sent on: the radio had sent on enough packets in the last 5 minutes",
  "digipeater.reason.repeats": "Not sent on: the radio had repeated enough packets in the last 5 minutes",
  "digipeater.reason.share": "Not sent on: enough messages or acks of this station were sent on in the last 5 minutes",
  "digipeater.reason.floor": "Not sent on: another packet of this station was sent on not long ago",
  "digipeater.reason.too_long": "Not sent on: the packet is {bytes} bytes, the radio takes {most} at most",
  "digipeater.reason.busy":
    "Not sent on: the radio could not send it in time, or another packet was already waiting for it",
  "digipeater.reason.displaced": "Not sent on: a packet from a gateway went in its place",
  "digipeater.reason.heard_again": "Not sent on: another station sent it on first",
} as const;
