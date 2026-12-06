"""Command handlers of the people who may mail the station."""

from .dispatch import Ctx, command
from .emailwire import EmailPeopleTake, EmailPersonAdd, EmailPersonRemove
from .handlers import refused


@command(EmailPersonAdd)
async def email_person_add(ctx: Ctx, cmd: EmailPersonAdd) -> None:
    with refused(cmd.cmd):
        await ctx.ctl.emailpeople.add(cmd.name, cmd.address)


@command(EmailPersonRemove)
async def email_person_remove(ctx: Ctx, cmd: EmailPersonRemove) -> None:
    with refused(cmd.cmd):
        await ctx.ctl.emailpeople.remove(cmd.name)


@command(EmailPeopleTake)
async def email_people_take(ctx: Ctx, cmd: EmailPeopleTake) -> None:
    with refused(cmd.cmd):
        await ctx.ctl.emailpeople.take((one.name, one.address, one.added) for one in cmd.people)
