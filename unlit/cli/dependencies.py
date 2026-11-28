import typer

from unlit.modules.profile.application.controller import ProfileController


def profile_controller(ctx: typer.Context) -> ProfileController:
    return ctx.obj.profile
