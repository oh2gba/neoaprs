"""The rules between a radio's control and its other settings, applied to a change before it is stored.

A value the operator sets that does not go with the rest is refused; a value a change of the control
leaves without meaning is cleared (a keying by the control when there is none, a speed the model does
not take, the mode a frequency choice sets once there is no control). The CAT port is kept: it claims its device only while a model is the control. No I/O."""

from collections.abc import Callable
from dataclasses import replace

from .config import SettingError
from .mercury import CONTROL, PTT_WITH_DEVICE, Keying, keying_of
from .radiospec import RadioSpec
from .rigmodels import RigModel
from .rigsetting import HAMLIB, Rig, rig_of

SamePort = Callable[[str, str], bool]
OWN_KEYS = ("rig", "rig_port", "rig_speed", "keying", "rig_mode")


def same_text(a: str, b: str) -> bool:
    return a.strip() == b.strip()


def _text(spec: RadioSpec, key: str) -> str:
    return str(spec.settings.get(key, ""))


def _keying(text: str) -> Keying | None:
    try:
        return keying_of(text) if text.strip() else None
    except ValueError:
        return None


def _rig(text: str) -> Rig:
    try:
        return rig_of(text)
    except ValueError:
        return Rig("")


def keying_refusal(key: str, keying: Keying, rig: Rig, model: RigModel | None) -> SettingError | None:
    """Return why a keying by the control does not go with the control (`key` names the keying), else None."""
    if keying.kind != CONTROL:
        return None
    if rig.kind == "" or (keying.device and rig.kind != HAMLIB):
        return SettingError(
            key,
            "setting.keying_needs_control",
            {"value": keying.text},
            f"{key}: '{keying.text}' needs a radio's control that keys it so",
        )
    name = f"{model.maker} {model.name}" if model is not None else ""
    if model is not None and not keying.device and not model.ptt:
        return SettingError(
            key, "setting.keying_model_no_ptt", {"model": name}, f"{key}: the {name} cannot be keyed by its control"
        )
    if model is not None and keying.device == "rts" and model.handshake == "hardware":
        return SettingError(
            key,
            "setting.keying_on_handshake",
            {"model": name},
            f"{key}: RTS of the CAT port is the handshake line of the {name}",
        )
    return None


def _speed_cleared(after: RadioSpec, changed: set[str], model: RigModel | None) -> bool:
    """Return whether a stored speed the control does not take is cleared; raise SettingError when the change sets it."""
    speed = _text(after, "rig_speed").strip()
    if not speed or (model is not None and speed.isdigit() and model.takes(int(speed))):
        return False
    if "rig_speed" in changed:
        key = f"radio/{after.id}/rig_speed"
        raise SettingError(
            key, "setting.rig_speed", {"value": speed}, f"{key}: {speed!r} is not a speed the radio's control takes"
        )
    return True


def _keying_cleared(after: RadioSpec, changed: set[str], rig: Rig, same_port: SamePort) -> bool:
    """Return whether a keying by the control that the control no longer fits is cleared; raise SettingError when the
    change sets a keying that does not fit, or puts a keying line on the radio's own CAT port."""
    keying = _keying(_text(after, "keying"))
    if keying is None:
        return False
    if (refusal := keying_refusal(f"radio/{after.id}/keying", keying, rig, rig.rig_model)) is not None:
        if "keying" in changed:
            raise refusal
        return True
    cat = _text(after, "rig_port").strip()
    if keying.kind in PTT_WITH_DEVICE and rig.kind == HAMLIB and cat and same_port(keying.device, cat):
        key = f"radio/{after.id}/{'keying' if 'keying' in changed else 'rig_port' if 'rig_port' in changed else 'rig'}"
        raise SettingError(
            key,
            "setting.keying_on_cat_port",
            {"value": keying.device},
            f"{key}: {keying.device} is the radio's CAT port and cannot key it",
        )
    return False


def settled(before: RadioSpec, after: RadioSpec, same_port: SamePort = same_text) -> RadioSpec:
    """Return the radio as a change leaves it: what it sets is checked against the rest, what a change of the
    control leaves without meaning is cleared. Raise SettingError naming `radio/<id>/<key>` for a refusal."""
    changed = {key for key in OWN_KEYS if _text(before, key) != _text(after, key)}
    if not changed:
        return after
    rig = _rig(_text(after, "rig"))
    if "rig_port" in changed and (port := _text(after, "rig_port").strip()) and rig.kind != HAMLIB:
        key = f"radio/{after.id}/rig_port"
        raise SettingError(
            key,
            "setting.rig_port_without_model",
            {"value": port},
            f"{key}: {port} is a CAT port, which only a radio model has",
        )
    mode = _text(after, "rig_mode").strip()
    if "rig_mode" in changed and mode and rig.kind == "" and after.rtype.field("rig") is not None:
        key = f"radio/{after.id}/rig_mode"
        raise SettingError(
            key,
            "setting.rig_mode_without_control",
            {"value": mode},
            f"{key}: the mode {mode} needs a radio's control to set it",
        )
    cleared = {
        key: ""
        for key, gone in (
            ("rig_speed", _speed_cleared(after, changed, rig.rig_model)),
            ("keying", _keying_cleared(after, changed, rig, same_port)),
            ("rig_mode", "rig" in changed and rig.kind == "" and bool(mode)),
        )
        if gone
    }
    return replace(after, settings={**after.settings, **cleared}) if cleared else after
