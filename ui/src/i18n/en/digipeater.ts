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
  "digipeater.reason.trapped": "Its path asked for {hops} hops: sent on once, the rest used up",
  "digipeater.reason.internet": "Not sent on: it came from the Internet",
  "digipeater.reason.duplicate": "Not sent on: the same packet was on the air {sec} s ago",
  "digipeater.reason.position_soon":
    "Not sent on: its last position went on {minutes} min ago ({every} min between positions)",
  "digipeater.reason.position_still":
    "Not sent on: it has not moved {distance} and its last position went on {minutes} min ago ({every} min for a station that stands still)",
  "digipeater.reason.kind_soon_weather":
    "Not sent on: its last weather report went on {minutes} min ago ({every} min between them)",
  "digipeater.reason.kind_soon_status":
    "Not sent on: its last status went on {minutes} min ago ({every} min between them)",
  "digipeater.reason.kind_soon_telemetry":
    "Not sent on: its last telemetry went on {minutes} min ago ({every} min between them)",
  "digipeater.reason.kind_soon_object": "Not sent on: this object went on {minutes} min ago ({every} min between them)",
  "digipeater.reason.kind_soon_item": "Not sent on: this item went on {minutes} min ago ({every} min between them)",
  "digipeater.reason.kind_soon_other":
    "Not sent on: its last packet of this kind went on {minutes} min ago ({every} min between them)",
  "digipeater.reason.not_sent": "Not sent on",
  "digipeater.reason.station_full": "Not sent on: {call} has had its share for now",
  "digipeater.reason.unreadable": "Not sent on: it could not be read",
  "digipeater.reason.query": "Not sent on: a query is answered by the station that hears it",
  "digipeater.reason.for_us": "Not sent on: a message to this station",
  "digipeater.reason.burst": "Not sent on: the radio had sent the most it sends in a burst",
  "digipeater.reason.budget": "Not sent on: the radio had sent again the most it sends again in 5 minutes",
  "digipeater.reason.repeats": "Not sent on: the radio had repeated the most it repeats in 5 minutes",
  "digipeater.reason.share": "Not sent on: the station's share of messages or acks in 5 minutes went out",
  "digipeater.reason.floor":
    "Not sent on: a packet of the station that is no message went out within the radio's floor",
  "digipeater.reason.too_long": "Not sent on: {bytes} bytes, the radio carries {most}",
  "digipeater.reason.busy": "Not sent on: the radio was keyed or busy for too long, or another frame waited for it",
  "digipeater.reason.displaced": "Not sent on: a gateway's frame took its place",
  "digipeater.reason.heard_again": "Not sent on: another station's copy was heard first",
} as const;
