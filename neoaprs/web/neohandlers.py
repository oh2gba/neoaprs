"""Command handlers of Neo: `neo_say` and `neo_look`."""

from neoaprs.coded import CodedError

from .dispatch import Ctx, UserError, command
from .neowire import NeoLook, NeoSay


@command(NeoSay)
async def neo_say(ctx: Ctx, cmd: NeoSay) -> None:
    # Not a transmission: no call is needed and RX only does not matter.
    try:
        await ctx.ctl.neo.say(cmd.text, cmd.lang, cmd.page)
    except CodedError as e:
        raise UserError(f"{cmd.cmd}: {e}", e.code, params=e.params) from None


@command(NeoLook)
async def neo_look(ctx: Ctx, cmd: NeoLook) -> None:
    ctx.ctl.neo.look()
