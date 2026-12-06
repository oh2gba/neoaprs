"""The radio an email goes out on (plan rule 3.5), from the radios and the operator's choice.

The choice is `email/radio`: a radio's id, or INTERNET. An email goes out once, on the one way chosen; no I/O.
"""

from collections.abc import Iterable

from .radiospec import RadioId, RadioSpec, senders, unheard_radio
from .radiotype import RadioTypeError


INTERNET: RadioId = 0


def gateway_heard(spec: RadioSpec) -> bool:
    """Return whether internet gateways hear the radio (its `gateway_heard`); False if unknown."""
    try:
        return spec.rtype.allowed.gateway_heard
    except RadioTypeError:
        return False


def email_radio(specs: Iterable[RadioSpec], chosen: RadioId | None) -> RadioId | None:
    """Return the radio an email goes out on: the only sender, else the chosen, else the first.

    None when Internet is the choice, or no radio can send."""
    pool = list(specs)
    if chosen == INTERNET:
        return None
    on = [spec.id for spec in senders(pool)]
    if len(on) == 1:
        return on[0]
    if chosen is not None and chosen in on:
        return chosen
    return unheard_radio(pool)


def by_internet(specs: Iterable[RadioSpec], chosen: RadioId | None) -> bool:
    """Return whether the choice is Internet, or no radio can send and the Internet is all there is."""
    return chosen == INTERNET or not senders(specs)
