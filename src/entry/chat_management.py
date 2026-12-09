"""Interactive resource management shares the same Click operations as the CLI."""
import shlex
import sys

import click


def prompt_workspace_trust(repo, settings):
    if not sys.stdin.isatty():
        return
    from durable_runtime.store import DurableRuntimeStore
    from durable_runtime.workspace_trust import read_trust, change_scopes
    from project_memory.identity import ProjectIdentityResolver
    with DurableRuntimeStore(ProjectIdentityResolver.resolve(repo), settings.root,
                             timeout_ms=settings.busy_timeout_ms) as store:
        scopes = {"project_guidance", "project_skills"}
        if scopes <= read_trust(store):
            return
        answer = click.prompt(f"Load Skill documents and AGENTS.md from {repo}? Type trust to allow",
                              default="", show_default=False)
        if answer.strip().lower() == "trust":
            change_scopes(store, scopes, grant=True)


def dispatch(ctx, group, argument, defaults, *, allowed=None):
    try:
        args = shlex.split(argument)
        if not args or args[0] not in (allowed or group.commands):
            click.echo("Available: " + ", ".join(sorted(allowed or group.commands)))
            return
        command = group.commands[args[0]]
        with command.make_context(args[0], args[1:], parent=ctx, default_map=defaults) as child:
            command.invoke(child)
        return True
    except click.exceptions.Exit:
        pass
    except (ValueError, OSError, click.ClickException, click.Abort) as exc:
        click.echo(f"Command failed: {exc}", err=True)
