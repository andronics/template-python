# Migrating existing projects

One prompt per project, run in that project's own Claude Code session. Each one replaces `.copier-answers.yml`
with the stacked templates' answers files in one reviewed PR, after a 3-way merge of every template file
(the old template's version → the new templates', onto the project's).

| Project | From | Prompt |
|---|---|---|
| metalayerlab/interpose | project-template v0.1.18, library | [interpose.md](interpose.md) |
| metalayerlab/sluice | project-template v0.1.15, cli + image | [sluice.md](sluice.md) |
| metalayerlab/mitm-proxy | project-template v0.1.17, service + image | [mitm-proxy.md](mitm-proxy.md) |

They use template-base `v2.0.2`, template-python `v2.0.0` and template-container `v2.0.0`, the first releases of the overlays.

A project that was never made from a template has no old render to merge against: follow
[no-template-history.md](no-template-history.md) (a 2-way merge; first used for andronics/trackie). Its
section 7 covers a staged migration, where the old code keeps running for a few PRs.

## After a template update

Changes a template update can't make, because the files are the project's (`src/`, `tests/`):

| Change | For | Prompt |
|---|---|---|
| `config.py` on interpose's settings engine (decision [0003](../decisions/0003-interpose-config.md)) | `service` and `cli` projects made before it | [interpose-config.md](interpose-config.md) |
| A `health` command in `cli.py` (decision [0010](../decisions/0010-health-command.md)) | a `service` made before it | [health-command.md](health-command.md) |
| `kind: cli` to `kind: stdlib-cli`: standard library only, run as `python3 -IS` (decision [0011](../decisions/0011-stdlib-cli-kind.md)) | a `cli` project that must import nothing from PyPI (rootctl) | [stdlib-cli.md](stdlib-cli.md) |

## Porting a service to FastAPI

`kind: service` is FastAPI on uvicorn only (decision [0004](../decisions/0004-fastapi-only.md)). A Flask or
Starlette service (trackie, qbt-rules, ferryman) is ported in its migration PR, after the templates are
applied, so the skeleton's `api.py`, `cli.py serve`, `tests/unit/test_api.py` and wiki are the starting point:

- **Routes** move into `create_app(config)` in `api.py`, each with a `summary` (the wiki's endpoint table is
  generated from the OpenAPI schema). Request bodies and responses become Pydantic models; plain `def`
  endpoints keep synchronous code (requests, sqlite) working in FastAPI's thread pool.
- **Health:** `health_path` stays dependency-free; `/readyz` answers 503 while a dependency is down (the k8s
  readiness probe reads it). Keep any old health path as an extra route until its callers move.
- **Server:** `serve` runs uvicorn with the app object. Drop gunicorn, its config and any `gunicorn ... app:app`
  command; the Dockerfile, systemd unit and contrib manifests already run `<project> serve`. One process per
  pod: scale by replicas, never `--workers` (decision [0008](../decisions/0008-process-model.md), the wiki's
  Deployment page). A `workers` setting the old config had goes; if it must stay readable for a release, a
  value above 1 is a `ConfigError` that says to scale by replicas.
- **Background threads** (pollers, workers, schedulers) start and stop in the skeleton's FastAPI `lifespan`,
  not at import or app creation: register each in `create_app` with `threads.add("worker", run)`, where
  `run(stop)` loops until the `threading.Event` it gets is set (`BackgroundThreads` in `api.py`, decision
  [0006](../decisions/0006-lifespan-threads.md)). The lifespan starts them, and on shutdown sets `stop` and
  joins each with a timeout, logging a warning naming any still running; `/readyz` answers 503 naming any
  that died. Tests that build the app without `with TestClient(app)` never start them.
- **Metrics:** the skeleton serves `/metrics` from an interpose `Registry` (`app.state.metrics`, decision
  [0007](../decisions/0007-metrics-endpoint.md)). Re-declare prometheus_client metrics as interpose
  `Counter`, `Gauge` and `Histogram` on it, keeping their names, and drop prometheus_client's multiprocess
  mode (one process per pod). Label values are declared up front (`Label("status", [...])`).
  - **Don't keep prometheus_client behind an extra.** The image installs only the extras the Copier
    answer `image_extras` names, none by default (the Dockerfile is template-python's; template-container
    builds and publishes it). An app whose metrics need a `metrics` extra can't turn them on in the
    shipped image. The Registry needs no extra. If prometheus_client must stay, make it a main dependency,
    or answer `image_extras` with the extra, which adds `--extra metrics` to the Dockerfile's `uv sync`
    lines (CI's tests still don't install it):

    ```sh
    uvx copier update --trust --defaults --skip-tasks --vcs-ref <python _commit> -a .copier-answers.stack-python.yml -d 'image_extras=[metrics]'
    ```
- **Removing Flask** removes what came with it. Starlette's `SessionMiddleware` imports `itsdangerous`
  when its module loads, so without it the app fails at startup (and the tests at collection) with
  `ModuleNotFoundError`; `Jinja2Templates` needs `jinja2`. FastAPI depends on neither. Add each one the app
  uses to `dependencies` in the PR that drops Flask (andronics/qbt-rules#40).
- **Server-rendered pages use relative URLs.** Starlette's `request.url_for` returns an absolute URL, built
  from the request's host and the app's `root_path`, and the skeleton's `serve` sets no `root_path`.
  Behind a proxy that strips a path prefix (nginx `location /app/ { proxy_pass http://backend/; }`), every
  link, form action, asset URL and redirect built from it leaves the prefix. Make each one relative to the
  current page: take the target's path (`request.url_for(name).path`), make it relative to
  `request.url.path`, and start it with `./` or `../` so it can't be read as a scheme or a host. A
  `RedirectResponse` takes the same relative URL; the browser resolves it against the request's. A
  `?next=` parameter holds an app path, reduced to a same-origin one. The pages then work under any prefix,
  with no setting. qbt-rules' `web.relative_url` and its templates' `href` do this, tested behind nginx
  under `/qbt/` (andronics/qbt-rules#40).
- **Errors** are `{"detail": "..."}` (`HTTPException`); keep the old shape only if a client depends on it,
  and say so in a design record.
  - **Your own 500 body needs a middleware.** A handler registered for `Exception` (or 500) runs in
    Starlette's `ServerErrorMiddleware`, which sends its response and then re-raises: the server logs an
    unhandled error, `TestClient` raises it, and the app's other middleware sees the exception, not a 500.
    Catch it in a small ASGI middleware instead, added first so it is the innermost:

    ```python
    class CatchAll:
        def __init__(self, app: ASGIApp) -> None:
            self.app = app

        async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
            if scope["type"] != "http":
                return await self.app(scope, receive, send)
            started = False

            async def send_wrapper(message: Message) -> None:
                nonlocal started
                started = started or message["type"] == "http.response.start"
                await send(message)

            try:
                await self.app(scope, receive, send_wrapper)
            except Exception:
                logger.exception("unhandled error: %s %s", scope["method"], scope["path"])
                if started:
                    raise  # half sent: let the server close the connection
                await JSONResponse({"error": "Internal Server Error"}, 500)(scope, receive, send)


    app.add_middleware(CatchAll)
    ```
  - **Status phrases changed in Python 3.13.** `HTTPStatus` now uses RFC 9110's: 413 is "Content Too
    Large" (was "Request Entity Too Large"), 422 "Unprocessable Content" (was "Unprocessable Entity"), 414
    "URI Too Long", 416 "Range Not Satisfiable". Starlette's default `HTTPException` detail comes from
    `HTTPStatus`, so an error body that names the status changes with the Python version. An app keeping
    the old bodies needs an explicit table of the phrases it wrote (status → phrase), not `HTTPStatus(...).phrase`.
- **Tests:** Flask's `test_client()` / pytest-flask become `fastapi.testclient.TestClient`. Keep each old
  route's test, pointed at the new app, so the port shows nothing a client sees changed. Until then, the
  Flask tests run under the template's `filterwarnings = ["error"]`: a response that holds a file or a
  stream (`send_file`, a generator) and is never closed warns when it is collected, and that fails the test.
  Close each one: `with client.get("/x") as r:`, or `r.close()`.

## Porting a CLI to Typer

A `service` or `cli` project's skeleton `cli.py` is Typer: `version`, `config` and, for a service,
`serve`. An argparse or Click CLI is ported onto it, in its own PR when the migration is staged:

- **In `Annotated` style, never pass a default or metavar positionally to `typer.Option`: the first
  positional arguments are flag declarations.** Give flags explicitly (`"--context"`) and the metavar by
  keyword; the default goes after `=`:

  ```python
  context: Annotated[str | None, typer.Option(None, metavar="CONTEXT")] = None  # crashes at startup
  context: Annotated[str | None, typer.Option("--context", metavar="CONTEXT")] = None
  ```

  On Typer 0.27.3 and Click 8.5.0, a `None` there crashes the CLI at startup (`AttributeError: 'NoneType'
  object has no attribute 'isidentifier'`). A string meant as a default or metavar becomes a declaration:
  `typer.Option("CONTEXT")` fails with `TypeError: Name 'context' defined twice`, and
  `typer.Option("config.toml")` silently makes `config.toml` the option's only flag, so `--context` is gone.
- **Name every option's flag.** Without one, Typer 0.27.3 takes it from the parameter's name (`hash_` is
  `--hash-`), except that a metavar matching that name, ignoring case, sets its spelling: `context` with
  `metavar="CONTEXT"` is `--CONTEXT` (Typer 0.20 gave `--context`). Any other metavar leaves the flag alone.
- **Tests match error text without colours.** In CI, rich colours Click's usage errors: Typer forces a
  terminal when `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` is set, reading them once at import, so the
  environment given to `CliRunner.invoke` can't turn it off, and `NO_COLOR` still leaves bold. The codes
  split the text (`--hash` is written as `-` and `-hash`), so a test that passes locally fails in CI. Strip
  them before matching, with `re.sub(r"\x1b\[[0-9;]*m", "", result.output)`, and match a short phrase:
  the error box wraps at the terminal's width.

