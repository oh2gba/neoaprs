"""The gateway plan's case T15: the evening of 3 December replayed on the test air from the support file
(tests/fixtures/air/evening-3dec.json), the same sends and the losses the logs show."""

from pathlib import Path

import pytest

from neoaprs.radiospec import FM_ID, HF_ID
from tests.support.env import Env
from tests.support.files import FIXTURES
from tests.support.planair import attempts, state
from tests.support.testair import AirWorld, load_evening

# Delivered on the evening itself: OH2CUB's one message whose ack came back as a reply-ack
EVENING_DELIVERED = 1
STEP_SEC = 2.0


async def replay(tmp_path: Path, seed: int = 1) -> tuple[AirWorld, list[tuple[Env, object, dict[str, object]]]]:
    evening = load_evening(FIXTURES / "air" / "evening-3dec.json")
    w = AirWorld(tmp_path, seed=seed)
    for call, s in evening["stations"].items():  # type: ignore[attr-defined]
        await w.add(call, s["lat"], s["lon"], fm=s["fm"], hf=s["hf"], **s["settings"])
    for call, options in evening["digipeaters"].items():  # type: ignore[attr-defined]
        w.packet.digipeater(call, **options)
    for link in evening["packet_links"]:  # type: ignore[attr-defined]
        w.link(link["from"], link["to"], link.get("loss", 0.0), one_way=link.get("one_way", False))
    for link in evening["hf_links"]:  # type: ignore[attr-defined]
        w.hf_link(link["from"], link["to"], link.get("loss", 0.0), one_way=link.get("one_way", False))
    await w.start()
    events = sorted(
        [(e["at"], "send", e) for e in evening["sends"]] + [(p["at"], "path", p) for p in evening["paths"]],  # type: ignore[attr-defined]
        key=lambda item: item[0],
    )
    sent: list[tuple[Env, object, dict[str, object]]] = []
    now = 0.0
    for at, kind, event in events:
        await w.run(at - now, step=STEP_SEC)
        now = float(at)
        e = w[event["station"] if kind == "path" else event["from"]]
        if kind == "path":
            await e.ctl.prefbook.set_path(event["for"], event["path"], HF_ID)
        else:
            sent.append((e, await e.ctl.messaging.send(event["to"], event["text"]), event))
    await w.run(600, step=STEP_SEC, stop=lambda: all(state(e, r) in ("acked", "failed") for e, r, _ in sent))
    return w, sent


@pytest.mark.nightly("replays forty minutes of four whole stations and three digipeaters on the test air")
async def test_t15_the_evening_replayed_more_is_delivered_each_loss_is_a_lost_frame_and_nothing_is_refused(
    tmp_path: Path,
) -> None:
    w, sent = await replay(tmp_path)
    delivered = [event["text"] for e, r, event in sent if state(e, r) == "acked"]
    failed = [(e, r, event) for e, r, event in sent if state(e, r) != "acked"]
    assert len(delivered) > EVENING_DELIVERED, delivered
    lost = [c.text for c in w.packet.log + w.hf_log if c.outcome in ("lost", "collision")]
    for _, _, event in failed:
        text = str(event["text"])
        assert any(text in t for t in lost), f"{text}: no lost frame explains it"
    gw = w["OH2GBA"]
    held = sum(
        count.held
        for radio in (FM_ID, HF_ID)
        for count in gw.ctl.radios.get(radio).stats.passed.values()  # type: ignore[union-attr]
    )
    assert held == 0, "nothing refused by the allowance"
    for e, r, event in sent:
        paths = attempts(e, r)
        typed = e.ctl.prefbook.path_on(str(event["to"]), HF_ID if e.hf_radio is not None else FM_ID)
        # (a path the operator set, for the station or as the radio's Path with nothing learned, is kept)
        radio_path = ",".join(e.ctl.prefbook._radio_path(FM_ID if e.hf_radio is None else HF_ID))  # type: ignore[attr-defined]
        own = typed is not None or all(radio_path.startswith(p) for p in paths)
        # (the wide path itself, when it is also the route learned, has nothing to turn to)
        own = own or all("WIDE2-2" in p for p in paths)
        if len(paths) == 4 and not own and e.ctl.stationbook.get(str(event["to"])) is not None:
            assert len(set(paths)) > 1, f"{event['text']}: four times by one route that never arrived"
