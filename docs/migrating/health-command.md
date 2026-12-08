# Add the `health` command to an existing service

For a `kind: service` project made before decision [0010](../decisions/0010-health-command.md). The image's
HEALTHCHECK now runs `/opt/venv/bin/<project> health`. `copier update` brings the new HEALTHCHECK (the Dockerfile
is template-owned) but not the command, because `src/` is the project's: without it the container goes
unhealthy while the app serves fine. Add the command **in the same PR as the template update**.

Run this in the project's own Claude Code session:

> Add the `health` command to `src/<package>/cli.py`, in the same PR as the template-python update.
>
> 1. Render a fresh project (`copier copy` of template-python at the version you are updating to, same
>    answers) and copy its `health` command, the `WILDCARD_HOSTS` constant and the `health` tests in
>    `tests/unit/test_cli.py` (with the `free_port`, `running_app` and `answering` fixtures) into the project.
>    Keep the project's own imports and style; the command uses only the standard library.
> 2. It loads the config as `serve` does, asks `http://<listen.host>:<listen.port><health_path>` (`127.0.0.1`
>    when the host is `0.0.0.0` or `::`), and exits 0 on 2xx, 1 on anything else, 2 on a config error.
>    `--ready` asks `/readyz`. The HEALTHCHECK doesn't pass it.
> 3. A project whose entry point is still legacy code (no Typer CLI yet) must accept `health` from the first
>    PR: give it the same behaviour behind that name, and see section 7 of
>    [no-template-history.md](no-template-history.md).
> 4. Run the project's Definition of done, then build the image and wait for
>    `docker inspect --format '{{.State.Health.Status}}' <container>` to say `healthy`. Template-container's
>    smoke test doesn't check this, so a missing command would pass CI.

Services made before it: mitm-proxy, qbt-rules and trackie (sluice is `kind: cli`, which has no `health`).
