"""Render template-base, then template-python (and template-container for an image), across the
matrix in conftest.py, and check the projects that result.

    uv run pytest -n auto         # every test (../template-base, or $TEMPLATE_BASE)
    uv run pytest -m docker       # also the Docker-only checks: secrets, markdownlint, hadolint, actionlint

Each render must pass its own Definition of done unchanged: `sh scripts/checks.sh`, then the
project's lint, format, type check, tests and generated-wiki check.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml
from conftest import BASE, MATRIX, render
from stacking import GIT, ROOT, checks, commit, copy, sh, stage

SLOTS = [".github/workflows/stack-ci.yml", ".agents/stack.md", ".gitignore", ".pre-commit-config.yaml",
         ".claude/settings.json", "README.md", ".github/dependabot.yml", ".github/pull_request_template.md",
         ".github/ISSUE_TEMPLATE/config.yml"]  # fmt: skip
# Files project-template v0.1.23 rendered that are now another template's (decision 0001).
NOT_OURS = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", "LICENSE", ".editorconfig", ".gitleaks.toml",
            ".github/workflows/base-ci.yml", ".github/workflows/template-update.yml", ".github/workflows/pr-title.yml",
            ".github/copilot-instructions.md", ".github/CODEOWNERS",
            "scripts/checks.sh", "scripts/bootstrap.sh", "scripts/post-update.sh", "scripts/check-docs-secrets.sh",
            "scripts/repo-boundary.py", "scripts/repo-metadata.py", "scripts/base-contract.py"]  # fmt: skip


def run(project: Path, *cmd: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    return subprocess.run(cmd, cwd=project, capture_output=True, text=True, env=env)


def test_renders_once_per_variant(request: pytest.FixtureRequest, variant: str) -> None:
    """Under xdist, each variant's tests share one worker, so it renders once (conftest.py, --dist loadgroup)."""
    if os.environ.get("PYTEST_XDIST_WORKER") and request.config.getoption("dist") == "loadgroup":
        assert request.node.nodeid.endswith(f"@{variant}"), "xdist isn't grouping by variant"


def test_checks_pass(project: Path) -> None:
    result = checks(project)
    assert result.returncode == 0, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == "00-base OK" and lines[-1] == "20-python OK", lines
    assert re.fullmatch(r"wiki OK( \(\d+ warning\(s\); --verbose lists them\))?", lines[1]), lines



def test_release_pr_is_strict(project: Path) -> None:
    """Only the project's own Release PR runs the wiki check strictly: GITHUB_HEAD_REF=release-please--*
    fails a skeleton wiki that still holds guidance. The tests' other renders never see it (conftest.py)."""
    env = {**os.environ, "GITHUB_HEAD_REF": "release-please--branches--main"}
    result = subprocess.run(["sh", "scripts/checks.sh"], cwd=project, capture_output=True, text=True, env=env)
    assert result.returncode != 0 and "unwritten guidance" in result.stdout + result.stderr, result.stdout
    assert "GITHUB_HEAD_REF" not in os.environ

DOD = [
    ("uv", "sync", "--locked", "--quiet"),
    ("uv", "run", "ruff", "check"),
    ("uv", "run", "ruff", "format", "--check"),
    ("uv", "run", "mypy"),
    ("uv", "run", "pytest", "-p", "no:cacheprovider"),
    ("uv", "run", "scripts/gen-wiki.py", "--check"),
]


def test_definition_of_done(project: Path) -> None:
    """The project's own lint, format, type check, tests and wiki check, as stack-ci.yml runs them."""
    for cmd in DOD:
        result = run(project, *cmd)
        assert result.returncode == 0, f"{' '.join(cmd)}:\n{result.stdout}\n{result.stderr}"
    if (project / "scripts/check-stdlib.py").is_file():  # stdlib-cli (decision 0011)
        result = run(project, "uv", "run", "scripts/check-stdlib.py")
        assert (result.returncode, result.stdout) == (0, "stdlib OK\n"), result.stdout + result.stderr
    if (project / "scripts/check-manifests.sh").is_file():
        result = run(project, "bash", "scripts/check-manifests.sh")
        assert result.returncode == 0 and "manifests OK" in result.stdout, result.stdout + result.stderr


def test_opentelemetry_cap(project: Path, variant: str) -> None:
    """A service never locks opentelemetry-api 1.46.0, which breaks fastapi, and the cap says why and until when."""
    if MATRIX[variant]["kind"] != "service":
        return
    packages = tomllib.loads((project / "uv.lock").read_text())["package"]
    locked = [p["version"] for p in packages if p["name"] == "opentelemetry-api"]
    assert locked and "1.46.0" not in locked, locked
    lines = (project / "pyproject.toml").read_text().splitlines()
    i = lines.index('    "opentelemetry-api!=1.46.0",')
    assert lines[i - 2].strip().startswith("# cap: opentelemetry-api 1.46.0"), lines[i - 2]
    assert "# lift when:" in lines[i - 1] and "yanked on PyPI" in lines[i - 1] and "review on 2027-06-01" in lines[i - 1], lines[i - 1]


def test_openapi_snapshot(project: Path, variant: str) -> None:
    """A service commits its OpenAPI schema; gen-wiki.py writes it and fails when it's stale (decision 0005)."""
    snapshot = project / "docs/openapi.json"
    if MATRIX[variant]["kind"] != "service":
        assert not snapshot.exists()
        return
    schema = json.loads(snapshot.read_text())
    assert schema["info"]["version"] == "snapshot" and "/readyz" in schema["paths"]
    snapshot.write_text(snapshot.read_text().replace('"/readyz"', '"/ready"'))
    try:
        result = run(project, "uv", "run", "scripts/gen-wiki.py", "--check")
        assert result.returncode == 1 and "docs/openapi.json" in result.stdout, result.stdout + result.stderr
    finally:
        sh("git", "checkout", "--", "docs/openapi.json", cwd=project)
    ci = yaml.safe_load((project / ".github/workflows/stack-ci.yml").read_text())
    assert ci["jobs"]["api-breaking"]["if"] == "github.event_name == 'pull_request'"


@pytest.mark.docker
def test_docker_checks(project: Path) -> None:
    """The Definition of done's Docker-only checks, and the CI-only linters."""
    cmds = [("bash", "scripts/check-docs-secrets.sh"), ("bash", "scripts/check-markdown.sh"),
            ("docker", "run", "--rm", "-v", f"{project}:/repo", "-w", "/repo", "rhysd/actionlint:1.7.12", "-color")]  # fmt: skip
    if (project / "Dockerfile").is_file():
        cmds.append(("sh", "-c", "docker run --rm -i hadolint/hadolint:v2.16.1 < Dockerfile"))
    for cmd in cmds:
        result = run(project, *cmd)
        assert result.returncode == 0, f"{' '.join(cmd)}:\n{result.stdout}\n{result.stderr}"


def test_healthcheck_runs_the_health_command(project: Path, variant: str) -> None:
    """Decision 0010: a service image's HEALTHCHECK calls the project's own `health` command, from the
    venv rather than the PATH shim; a `cli` image has none, and only a service has the command."""
    kind = MATRIX[variant]["kind"]
    cli = project / "src/demo/cli.py"
    assert (kind == "service") == (cli.is_file() and "def health(" in cli.read_text()), variant
    dockerfile = project / "Dockerfile"
    if not dockerfile.is_file():
        return
    text = dockerfile.read_text()
    if kind != "service":
        assert "HEALTHCHECK" not in text
        return
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("HEALTHCHECK"))
    healthcheck = "\n".join(lines[start : start + 2])
    assert healthcheck.endswith('CMD ["/opt/venv/bin/demo", "health"]'), healthcheck
    assert "python" not in healthcheck


def test_markdown_lint_binary_first(tmp_path: Path) -> None:
    """A42: markdownlint-cli2 0.24.0 on PATH or in $CI_TOOLS_BIN runs first, another version is not
    used, and with neither it nor Docker, CI fails and a local run skips (offline, with a fake tool)."""
    script = ROOT / "template/scripts/check-markdown.sh"  # a plain file, not rendered
    tools, path, out = tmp_path / "tools", tmp_path / "path", tmp_path / "args"
    tools.mkdir()
    path.mkdir()
    fake = tools / "markdownlint-cli2"
    fake.write_text(f'#!/bin/sh\nif [ "$1" = "--version" ]; then echo "markdownlint-cli2 v0.24.0 (markdownlint v0.40.0)"; exit 0; fi\n'
                    f'echo "$@" > "{out}"\n')  # fmt: skip
    fake.chmod(0o755)
    for name in ("bash", "dirname", "head", "grep", "sh"):
        (path / name).symlink_to(shutil.which(name) or name)

    def go(ci: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        out.unlink(missing_ok=True)
        return subprocess.run([str(script)], capture_output=True, text=True, check=False, env={"CI": ci, **env})

    for env in ({"PATH": f"{tools}:{path}"}, {"PATH": str(path), "CI_TOOLS_BIN": str(tools)}):
        result = go("true", env)
        assert result.returncode == 0 and "docs/wiki/*.md" in out.read_text(), result.stdout + result.stderr
    fake.write_text(fake.read_text().replace("v0.24.0", "v0.1.0"))
    env = {"PATH": str(path), "CI_TOOLS_BIN": str(tools)}
    result = go("true", env)
    assert result.returncode == 1 and not out.exists() and "docker" in result.stdout, result.stdout
    assert go("", env).returncode == 0


# template-base decision 0009, section 2: the jobs that may run on the self-hosted runner in CI_RUNNER, and
# the guard that keeps a public repository's jobs off it. Every other job stays hosted, with a comment saying why.
RUNNER_GUARD = "${{ github.event.repository.private && vars.CI_RUNNER || 'ubuntu-latest' }}"
GUARDED = {"stack-ci.yml": {"test", "api-breaking", "integration", "browser", "markdown"},
           "python-wiki.yml": {"docs-touched", "labels"}}  # fmt: skip
HOSTED = {"stack-ci.yml": {"manifests"}, "python-wiki.yml": {"publish"},
          "python-release.yml": {"release-please", "lock"}, "python-tag-check.yml": {"tag-check"}}  # fmt: skip


def job_block(text: str, job: str) -> str:
    """A job's lines in a rendered workflow (job keys at two spaces), comments included."""
    match = re.search(rf"^  {re.escape(job)}:\n(.*?)(?=^  \S|\Z)", text, re.MULTILINE | re.DOTALL)
    assert match, job
    return match.group(1)


def test_runner_guard(project: Path, variant: str) -> None:
    """Every job that may run self-hosted writes exactly the guard; no workflow reads CI_RUNNER any other way;
    every other job is ubuntu-latest with a comment saying why it stays hosted."""
    answers = MATRIX[variant]
    want = {"test", "browser", "markdown", "docs-touched", "labels"}
    want |= {"api-breaking"} if answers["kind"] == "service" else set()
    want |= {"integration"} if answers.get("integration_ci") else set()
    seen = set()
    for name in set(GUARDED) | set(HOSTED):
        text = (project / ".github/workflows" / name).read_text()
        assert "CI_RUNNER" not in "\n".join(line for line in text.replace(RUNNER_GUARD, "").splitlines()
                                            if not line.lstrip().startswith("#")), name  # fmt: skip
        for job, spec in yaml.safe_load(text)["jobs"].items():
            if job in GUARDED.get(name, set()):
                assert spec["runs-on"] == RUNNER_GUARD, (name, job)
                seen.add(job)
            else:
                assert job in HOSTED.get(name, set()), f"{name}: {job} is neither guarded nor known to stay hosted"
                assert spec["runs-on"] == "ubuntu-latest", (name, job)
                assert re.search(r"#.*[Ss]tays? hosted", job_block(text, job)), f"{name}: {job} has no why"
    assert seen == want


def test_guarded_jobs_install_only_under_runner_temp(project: Path) -> None:
    """Decision 0009, resolved question 3: a job on CI_RUNNER installs nothing outside $RUNNER_TEMP, the
    workspace and the runner's tool cache. setup-uv's self-hosted defaults are under $HOME, so its cache
    and Python installs are pinned under the runner's temp folder (its GitHub-hosted defaults)."""
    for name, jobs in GUARDED.items():
        spec = yaml.safe_load((project / ".github/workflows" / name).read_text())["jobs"]
        for job in jobs & set(spec):
            for step in spec[job]["steps"]:
                assert not re.search(r"\$HOME|~/|\.local/", json.dumps(step)), (name, job, step)
                if step.get("uses", "").startswith("astral-sh/setup-uv@"):
                    assert step["with"]["cache-local-path"] == "${{ runner.temp }}/setup-uv-cache", job
                    assert step["env"]["UV_PYTHON_INSTALL_DIR"] == "${{ runner.temp }}/uv-python-dir", job
                if step.get("name") == "Install oasdiff":
                    assert 'tar -xzf "$RUNNER_TEMP/oasdiff.tar.gz" -C "$RUNNER_TEMP/bin"' in step["run"]
                if step.get("name") == "System packages":
                    assert step["run"].startswith("bash scripts/system-packages.sh build"), job


def test_browser_job_is_opt_in(project: Path) -> None:
    """The Browser tests job is skipped (no runner, no cost) unless the repository variable BROWSER_TESTS is
    `true`; it runs the `browser` marker with RUN_BROWSER=1, uploads traces on failure, pins every action by
    SHA, and Playwright is not a dependency of the template's own pyproject."""
    job = yaml.safe_load((project / ".github/workflows/stack-ci.yml").read_text())["jobs"]["browser"]
    assert job["if"] == "vars.BROWSER_TESTS == 'true'"
    steps = {step.get("name"): step for step in job["steps"]}
    assert steps["Browser tests"]["run"] == "uv run pytest -m browser --no-cov"
    assert steps["Browser tests"]["env"]["RUN_BROWSER"] == "1"
    assert "playwright install" in steps["Install Chromium"]["run"]
    assert steps["Upload traces"]["if"] == "failure()"
    for step in job["steps"]:
        if "uses" in step:
            assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", step["uses"]), step["uses"]
    assert "playwright" not in (project / "pyproject.toml").read_text().lower()


# template-base decision 0009, section 4: the limit of a job that runs on pull requests, 15 minutes unless the
# project raises it with CI_TIMEOUT_MINUTES; a job that never does has a fixed limit.
LIMIT = "${{ fromJSON(vars.CI_TIMEOUT_MINUTES || '15') }}"
LIMITS = {"stack-ci.yml": dict.fromkeys(["test", "api-breaking", "integration", "browser", "markdown", "manifests"], LIMIT),
          "python-wiki.yml": {"docs-touched": LIMIT, "labels": 5, "publish": 10},
          "python-release.yml": {"release-please": 10, "lock": 10},
          "python-tag-check.yml": {"tag-check": 15}}  # fmt: skip


def owned_limits(project: Path) -> dict[str, set[str]]:
    """Every job of this overlay's rendered workflows has its limit in LIMITS, a fixed one under a comment
    saying why; returns the jobs seen, by file."""
    seen: dict[str, set[str]] = {}
    for path in sorted((project / ".github/workflows").glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        if "Template-owned: template-python" not in "\n".join(text.splitlines()[:12]):
            continue
        for job, spec in yaml.safe_load(text)["jobs"].items():
            limit = LIMITS[path.name][job]  # a new job needs an entry
            assert spec.get("timeout-minutes") == limit, (path.name, job)
            comment = "" if limit == LIMIT else r"    #[^\n]*\n"
            line = rf"^{comment}    timeout-minutes: {re.escape(str(limit))}$"
            assert re.search(line, job_block(text, job), re.MULTILINE), (path.name, job)
            seen.setdefault(path.name, set()).add(job)
    return seen


def test_every_job_has_a_time_limit(project: Path, variant: str) -> None:
    """Every job this overlay renders carries timeout-minutes: the variable form on each that runs on pull
    requests, a fitted fixed limit with a comment on each that never does."""
    answers = MATRIX[variant]
    stack = {"test", "browser", "markdown"}
    stack |= {"api-breaking"} if answers["kind"] == "service" else set()
    stack |= {"integration"} if answers.get("integration_ci") else set()
    stack |= {"manifests"} if answers.get("container_image") or answers.get("contrib") else set()
    assert owned_limits(project) == {"stack-ci.yml": stack, "python-wiki.yml": set(LIMITS["python-wiki.yml"]),
                                     "python-release.yml": set(LIMITS["python-release.yml"]),
                                     "python-tag-check.yml": {"tag-check"}}  # fmt: skip


# name: (RUNNER_ENVIRONMENT, fake tools, contrib/system-packages.txt lines (None: no file), the script's lists,
# installed),
# then (exit code, text the output must hold, text it must not, tool calls the log must hold, must not).
PACKAGE_CASES = {
    "hosted-installs": ("github-hosted", {"apt-get", "sudo"}, "build: gcc libfoo-dev", "build", "",
                        0, [], [], ["sudo apt-get update", "apt-get install -y --no-install-recommends gcc libfoo-dev"], []),
    "hosted-no-sudo-skips": ("github-hosted", {"apt-get"}, "build: gcc", "build", "",
                             0, [], ["::error::"], [], ["apt-get"]),
    "hosted-none-listed": ("github-hosted", {"apt-get", "sudo"}, "build:", "build", "",
                           0, ["none listed"], [], [], ["apt-get", "sudo"]),
    "self-no-apt-fails": ("self-hosted", {"dpkg", "dpkg-query", "sudo"}, "build: gcc libfoo-dev", "build", "gcc libfoo-dev",
                          1, ["::error::", "gcc libfoo-dev", "no apt-get", "CI_RUNNER"], [], [], ["dpkg", "dpkg-query", "sudo"]),
    "self-no-apt-other-list": ("self-hosted", {"dpkg", "dpkg-query"}, "build:\nruntime: fuse3", "build", "",
                               0, ["none listed"], [], [], ["dpkg", "dpkg-query"]),
    "self-no-apt-integration": ("self-hosted", {"dpkg", "dpkg-query"}, "build:\nruntime: fuse3", "build runtime", "fuse3",
                                1, ["fuse3", "no apt-get"], [], [], ["dpkg", "dpkg-query"]),
    "self-no-apt-none-listed": ("self-hosted", set(), "build:\nruntime:", "build runtime", "",
                                0, ["none listed"], [], [], []),
    "self-apt-all-installed": ("self-hosted", {"apt-get", "dpkg-query", "sudo"}, "build: gcc\nruntime: fuse3", "build runtime",
                               "gcc fuse3", 0, ["all installed"], ["::error::"], ["dpkg-query -W"], ["apt-get", "sudo"]),
    "self-apt-missing-fails": ("self-hosted", {"apt-get", "dpkg-query", "sudo"}, "build: gcc libfoo-dev\nbuild: make",
                               "build", "gcc make", 1, ["::error::", "libfoo-dev"], ["gcc", "make"], [], ["apt-get", "sudo"]),
    # Decision 0009, section 10: the pacman keys, read only on a self-hosted runner without apt-get.
    "hosted-both-keys": ("github-hosted", {"apt-get", "sudo", "pacman"}, "build: gcc libfoo-dev\npacman-build: gcc libfoo",
                         "build", "", 0, [], ["::error::"],
                         ["sudo apt-get update", "apt-get install -y --no-install-recommends gcc libfoo-dev\n"], ["pacman"]),
    "self-apt-and-pacman": ("self-hosted", {"apt-get", "dpkg-query", "sudo", "pacman"}, "build: gcc\npacman-build: gcc",
                            "build", "gcc", 0, ["all installed"], ["::error::"], ["dpkg-query -W"], ["pacman", "apt-get", "sudo"]),
    "self-neither-pacman-only": ("self-hosted", {"dpkg-query"}, "build:\npacman-build: gcc", "build", "gcc",
                                 1, ["::error::", "(gcc)", "neither apt-get nor pacman"], [], [], ["dpkg-query"]),
    "self-pacman-all-satisfied": ("self-hosted", {"pacman", "dpkg-query"}, "build: gcc libfoo-dev\npacman-build: gcc libfoo",
                                  "build", "gcc libfoo", 0, ["all installed"], ["::error::"],
                                  ["pacman -T -- gcc libfoo\n"], ["dpkg-query"]),
    "self-pacman-one-missing": ("self-hosted", {"pacman"}, "build: gcc libfoo-dev\npacman-build: gcc libfoo", "build",
                                "gcc", 1, ["::error::", "libfoo", "pacman-build:"], ["gcc"], ["pacman -T -- gcc libfoo\n"], []),
    "self-pacman-apt-without-key": ("self-hosted", {"pacman"}, "build: gcc", "build", "gcc",
                                    1, ["::error::", "(gcc)", "no apt-get", "pacman-build: key is empty"], [], [], ["pacman"]),
    "self-pacman-integration-no-runtime-key": ("self-hosted", {"pacman"}, "build: gcc\nruntime: fuse3\npacman-build: gcc",
                                               "build runtime", "gcc fuse3", 1, ["(fuse3)", "pacman-runtime: key is empty"],
                                               [], ["pacman -T -- gcc\n"], []),
    "self-pacman-test-judges-build": ("self-hosted", {"pacman"}, "build: gcc\nruntime: fuse3\npacman-build: gcc",
                                      "build", "gcc", 0, ["all installed"], ["::error::", "fuse3"], ["pacman -T -- gcc\n"], []),
    "self-pacman-none-listed": ("self-hosted", {"pacman"}, "build:\nruntime:", "build runtime", "",
                                0, ["none listed"], [], [], ["pacman"]),
    "self-pacman-only-p-checked": ("self-hosted", {"pacman"}, "build:\nruntime:\npacman-runtime: fuse3", "build runtime", "",
                                   1, ["::error::", "fuse3", "pacman-runtime:"], [], ["pacman -T -- fuse3\n"], []),
    "self-pacman-repeated-key-unterminated": ("self-hosted", {"pacman"},
                                              "build: gcc libfoo-dev\npacman-build: gcc\npacman-build: libfoo", "build",
                                              "gcc", 1, ["::error::", "libfoo"], ["gcc"], ["pacman -T -- gcc libfoo\n"], []),
    "self-apt-unterminated": ("self-hosted", {"apt-get", "dpkg-query"}, "build: gcc\nbuild: make", "build", "gcc",
                              1, ["::error::", "make"], ["gcc"], ["dpkg-query -W -f=${Status} make"], ["apt-get"]),
    "hosted-unterminated": ("github-hosted", {"apt-get", "sudo"}, "build: gcc\nbuild: make", "build", "",
                            0, [], [], ["apt-get install -y --no-install-recommends gcc make\n"], []),
    # No contrib/system-packages.txt: hosted and apt-get runners pass as in v2.6.6; the pacman path can't tell.
    "hosted-missing-file": ("github-hosted", {"apt-get", "sudo"}, None, "build", "",
                            0, ["none listed"], ["::error::"], [], ["apt-get", "sudo"]),
    "self-apt-missing-file": ("self-hosted", {"apt-get", "dpkg-query", "sudo"}, None, "build runtime", "",
                              0, ["none listed"], ["::error::"], [], ["apt-get", "dpkg-query", "sudo"]),
    "self-pacman-missing-file": ("self-hosted", {"pacman"}, None, "build runtime", "",
                                 1, ["::error::", "can't be read"], [], [], ["pacman"]),
    "self-neither-missing-file": ("self-hosted", set(), None, "build", "", 1, ["::error::", "can't be read"], [], [], []),
}  # fmt: skip
# The cases whose file ends with no newline after its last line.
UNTERMINATED = {"self-pacman-repeated-key-unterminated", "self-apt-unterminated", "hosted-unterminated"}
# Names that break the name rule: each fails, named literally, before pacman runs (a file `zsh` sits in
# the project folder for the glob). `$(touch x)` is two words, and each is named.
for _bad, _named in (("-foo", ["'-foo'"]), ("z*", ["'z*'"]), ("$(touch x)", ["'$(touch'", "'x)'"]),
                     ("zsh>=1", ["'zsh>=1'"]), ("zsh\r", ["'zsh%0D'"]), ("#", ["'#'"])):  # fmt: skip
    PACKAGE_CASES[f"self-pacman-bad-name {_bad!r}"] = (
        "self-hosted", {"pacman"}, f"build: zsh\npacman-build: {_bad}", "build", "zsh",
        1, ["::error::", "isn't a package name", *_named], [], [], ["pacman"])
# pacman's answers that can't be read as satisfied or missing: (exit code, standard output).
PACMAN_FORCED = {"0 with output": (0, "gcc\n"), "127 with no output": (127, ""), "127 unlisted": (127, "gcc\nzsh\n"),
                 "1": (1, ""), "124": (124, ""), "255": (255, "")}  # fmt: skip
for _name, (_code, _out) in PACMAN_FORCED.items():
    PACKAGE_CASES[f"self-pacman-cant-tell {_name}"] = (
        "self-hosted", {"pacman"}, "build: gcc\npacman-build: gcc", "build", "gcc",
        1, ["::error::", "Can't tell", f"exited {_code}"], [], ["pacman -T -- gcc\n"], [])


@pytest.mark.parametrize("case", list(PACKAGE_CASES))
def test_system_packages(tmp_path: Path, case: str) -> None:
    """Decision 0009, resolved question 1: the System packages step on GitHub-hosted and self-hosted runners,
    with and without apt-get, and section 10's pacman check, through scripts/system-packages.sh against fake
    tools (offline)."""
    runner, fakes, listed, lists, installed, code, has, lacks, called, uncalled = PACKAGE_CASES[case]
    project, tools, path, log = tmp_path / "p", tmp_path / "fakes", tmp_path / "path", tmp_path / "calls"
    for d in (project / "scripts", project / "contrib", tools, path):
        d.mkdir(parents=True)
    shutil.copy(ROOT / "template/scripts/system-packages.sh", project / "scripts")
    end = "" if case in UNTERMINATED else "\n"
    if listed is not None:  # None: the file is missing
        (project / "contrib/system-packages.txt").write_text(f"# packages\n{listed}{end}", newline="")
    (project / "zsh").touch()  # for a glob to match, were one ever expanded
    log.touch()
    forced = next((PACMAN_FORCED[name] for name in PACMAN_FORCED if case == f"self-pacman-cant-tell {name}"), None)
    bodies = {
        "apt-get": "",
        "sudo": '[ "$1" != -n ] || shift; "$@"',
        "dpkg": "exit 1",
        "dpkg-query": 'for p in $INSTALLED; do [ "$p" = "$3" ] && { printf "install ok installed"; exit 0; }; done; exit 1',
        # pacman -T -- <names>: prints each name not installed and exits 127, or answers as the case forces.
        "pacman": ('[ "$1 $2" = "-T --" ] || exit 1; shift 2; code=0\n'
                   'for n; do f=0; for p in $INSTALLED; do [ "$p" = "$n" ] && f=1; done\n'
                   '[ $f = 1 ] || { printf "%s\\n" "$n"; code=127; }; done; exit $code') if forced is None else
                  f"printf '{forced[1]}'; exit {forced[0]}",
    }  # fmt: skip
    for name in fakes:
        (tools / name).write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\n{bodies[name]}\n')
        (tools / name).chmod(0o755)
    for name in ("bash", "dirname", "sed", "tr", "sh", "timeout"):
        (path / name).symlink_to(shutil.which(name) or name)
    before = sorted(p.name for p in project.iterdir())
    env = {"PATH": f"{tools}:{path}", "RUNNER_ENVIRONMENT": runner, "INSTALLED": installed}
    result = subprocess.run([shutil.which("bash") or "bash", str(project / "scripts/system-packages.sh"), *lists.split()],
                            capture_output=True, text=True, env=env, check=False, cwd=project)  # fmt: skip
    out, calls = result.stdout + result.stderr, log.read_text()
    assert result.returncode == code, out
    assert all(text in out for text in has), out
    assert sorted(p.name for p in project.iterdir()) == before, "the step wrote a file"
    errors = [line for line in out.splitlines() if line.startswith("::error::")]
    assert code == 1 or not errors, out  # one ::error:: line per failure, and only on failure
    if code == 1 and lacks:  # the missing ones are named, the installed ones aren't
        error = next(line for line in errors if "Not installed" in line)
        named = re.split(r"runner(?: \(pacman-\w+:\))?: ", error, maxsplit=1)[1].split(". ", 1)[0].split()
        assert named and not set(named) & set(lacks), error
    else:
        assert not any(text in out for text in lacks), out
    assert all(text in calls for text in called), calls
    assert not any(line.split()[0] == tool for line in calls.splitlines() for tool in uncalled), calls



def test_readers_skip_pacman_keys(project: Path, tmp_path: Path) -> None:
    """Decision 0009, section 10: every rendered reader of contrib/system-packages.txt, run over a file holding
    both kinds of keys, yields only the apt names. The hosted path is PACKAGE_CASES' hosted-both-keys."""
    listed = tmp_path / "system-packages.txt"
    listed.write_text("build: gcc\nruntime: fuse3\npacman-build: gcc-arch\npacman-runtime: fuse3-arch\n")
    dockerfile = project / "Dockerfile"
    if not dockerfile.is_file():
        assert "system-packages" not in "".join(p.read_text() for p in project.glob("*Dockerfile*"))
        return
    found = re.findall(r"sed -n '(s/\^(build|runtime):\/\/p)' /tmp/system-packages\.txt", dockerfile.read_text())
    assert [key for _, key in found] == ["build", "runtime"], found
    for expression, key in found:
        out = subprocess.run(["sed", "-n", expression, str(listed)], capture_output=True, text=True, check=True).stdout
        assert out.split() == {"build": ["gcc"], "runtime": ["fuse3"]}[key], (expression, out)

def test_never_asks_base_questions(base_src: Path) -> None:
    """One answer, one place: base's identity is read through _external_data (decision 0001)."""
    config = yaml.safe_load((ROOT / "copier.yml").read_text())
    # ask: false (base_answers) is recorded, never prompted.
    asked = {k for k, v in config.items()
             if not k.startswith("_") and v.get("when") is not False and v.get("ask") is not False}  # fmt: skip
    assert asked == {"package_name", "kind", "python_version", "port", "extra_ports", "health_path", "container_image",
                     "image_extras", "contrib", "puid_pgid", "timezone", "integration_ci", "integration_extras"}  # fmt: skip
    base = yaml.safe_load((base_src / "copier.yml").read_text())
    assert not asked & {k for k in base if not k.startswith("_")}
    assert config["_external_data"] == {"base": ".copier-answers.base.yml"}
    assert config["_answers_file"] == ".copier-answers.stack-python.yml"
    assert set(config["kind"]["choices"].values()) == {"service", "cli", "library", "stdlib-cli"}


def test_answers_files(project: Path, variant: str) -> None:
    stack = yaml.safe_load((project / ".copier-answers.stack-python.yml").read_text())
    expected = {k: v for k, v in MATRIX[variant].items() if k != "container"}
    assert {k: stack[k] for k in expected} == expected
    # Base's answers are never asked here; the overlay keeps a read-only copy for `copier update`.
    assert not set(stack) & set(BASE)
    assert stack["base_answers"]["project_name"] == "demo"
    assert (project / ".copier-answers.base.yml").is_file() and not (project / ".copier-answers.yml").exists()


def test_reads_base_answers(project: Path) -> None:
    assert (project / "README.md").read_text().startswith("# demo\n")
    assert "A demo project" in (project / "README.md").read_text()
    assert 'name = "demo"' in (project / "pyproject.toml").read_text()


@pytest.mark.parametrize(("base", "error"), [
    (None, "needs template-base first: .copier-answers.base.yml is missing"),
    ("v1.0.0", "needs template-base v2.0.0 or later; this project has v1.0.0"),
])  # fmt: skip
def test_needs_base_first(base: str | None, error: str, python_src: Path, base_src: Path, tmp_path: Path) -> None:
    """Base goes first, at the version the overlay needs; otherwise the copy fails and says why."""
    dst = tmp_path / "p"
    if base:
        copy(stage(base_src, tmp_path / "old-base", tag=base), dst, BASE)
    with pytest.raises(Exception, match=re.escape(error)):
        copy(python_src, dst, {"kind": "library"})


def test_fills_every_slot_and_prefixes_its_files(project: Path) -> None:
    for slot in SLOTS:
        assert (project / slot).is_file(), slot
    workflows = {p.name for p in (project / ".github/workflows").glob("*.yml")}
    base = {"base-ci.yml", "template-update.yml", "pr-title.yml"}
    ours = {w for w in workflows - base if not w.startswith("container-")}
    assert ours == {"stack-ci.yml", "python-release.yml", "python-wiki.yml", "python-tag-check.yml"}
    for d in ("checks.d", "bootstrap.d", "post-update.d"):
        names = [p.name for p in (project / "scripts" / d).glob("*.sh") if "base" not in p.name]
        assert all(re.match(r"\d\d-(python|container)", n) for n in names), names


# What GitHub's git answers when a repository's wiki has no first page yet, and when the network fails.
NO_WIKI = "remote: Repository not found.\nfatal: repository 'https://github.com/o/r.wiki.git/' not found"
NO_NETWORK = "fatal: unable to access 'https://github.com/o/r.wiki.git/': Could not resolve host: github.com"


@pytest.mark.parametrize(("stderr", "code", "annotation"), [(NO_WIKI, 0, "::notice::"), (NO_NETWORK, 1, "::error::")],
                         ids=["no-wiki", "no-network"])  # fmt: skip
def test_wiki_publish_skips_only_a_missing_wiki(project: Path, tmp_path: Path, stderr: str, code: int,
                                                annotation: str) -> None:  # fmt: skip
    """A repository that never created its wiki skips the publish with a notice, not a red main;
    any other failure to reach the wiki repository (auth, network) still fails. The step's shell
    runs as Actions runs it, against a git on PATH that fails the way GitHub's does."""
    steps = yaml.safe_load((project / ".github/workflows/python-wiki.yml").read_text())["jobs"]["publish"]["steps"]
    script = next(s["run"] for s in steps if s.get("name", "").startswith("Mirror docs/wiki/"))
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "git").write_text(f"#!/bin/sh\ncat >&2 <<'EOF'\n{stderr}\nEOF\nexit 128\n")
    (fake / "git").chmod(0o755)
    (tmp_path / "step.sh").write_text(script)
    env = {"PATH": f"{fake}:{os.environ['PATH']}", "TOKEN": "t", "GITHUB_REPOSITORY": "o/r",
           "RUNNER_TEMP": str(tmp_path), "GITHUB_WORKSPACE": str(project)}  # fmt: skip
    result = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(tmp_path / "step.sh")],
                            capture_output=True, text=True, env=env)  # fmt: skip
    assert result.returncode == code, result.stdout + result.stderr
    assert annotation in result.stdout, result.stdout
    assert not (tmp_path / "wiki").exists()


def test_every_template_file_is_marked(project: Path) -> None:
    """Every workflow and script names its owner near its top, so base's contract can check it."""
    for path in [*(project / ".github/workflows").glob("*.yml"), *(p for p in (project / "scripts").rglob("*")
                 if p.is_file() and "__pycache__" not in p.parts)]:  # fmt: skip
        head = "\n".join(path.read_text().splitlines()[:12])
        assert re.search(r"Template-owned: template-[a-z]+", head), path.relative_to(project)


def test_takes_none_of_base_files(base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """One owner per file: rendered alone (over an empty base answers file), python writes none of base's."""
    dst = tmp_path / "p"
    dst.mkdir()
    (dst / ".copier-answers.base.yml").write_text(
        "_commit: v2.0.0\nproject_name: demo\ndescription: d\ngithub_owner: o\n"
    )
    copy(python_src, dst, {"kind": "service", "container_image": True, "contrib": ["systemd"]})
    assert [f for f in NOT_OURS if (dst / f).exists()] == []


def test_agent_permissions(project: Path) -> None:
    """Agents may run every gh command except releases, repo delete and repo archive (template-base 0001)."""
    permissions = json.loads((project / ".claude/settings.json").read_text())["permissions"]
    assert "Bash(gh:*)" in permissions["allow"]
    for deny in ["Bash(gh release:*)", "Bash(gh api *releases*)", "Bash(gh repo delete:*)", "Bash(gh repo archive:*)",
                 "Edit(.copier-answers.*.yml)", "Edit(CHANGELOG.md)", "Edit(.release-please-manifest.json)"]:  # fmt: skip
        assert deny in permissions["deny"], deny


def test_no_unrendered_jinja(project: Path) -> None:
    leftovers = []
    for path in project.rglob("*"):
        if path.is_file() and ".git" not in path.parts and ".venv" not in path.parts:
            try:
                text = path.read_text()
            except UnicodeDecodeError:
                continue
            # This template's delimiters ({{branch}} and ${{ }} are docker/metadata-action's and Actions').
            if re.search(r"\[\[ |\[% |\[#!", text):
                leftovers.append(str(path.relative_to(project)))
    assert leftovers == []


def test_design_template_credits_people_only(project: Path) -> None:
    """Commits, PRs and docs never credit an AI (AGENTS.md): the record template asks for people only."""
    text = (project / "docs/design/0000-template.md").read_text()
    assert "Authors: <people>" in text
    assert not re.search(r"drafted by|assistant|\bAI\b|co-authored|generated (by|with)", text, re.I), text


def test_pr_template_names_no_ai(project: Path) -> None:
    """Commits, PRs and docs never credit an AI (AGENTS.md): the PR template asks if it was generated, not by what."""
    text = (project / ".github/pull_request_template.md").read_text()
    assert "- [ ] Generated: most of this was written by an AI assistant\n" in text
    assert "tool and model" not in text


HEADROOM = 0.75  # the skeleton may use at most 75% of the shared budget (template-base's test_base.py)


def test_stack_md_within_budget(project: Path) -> None:
    size = len((project / "AGENTS.md").read_text()) + len((project / ".agents/stack.md").read_text())
    assert size <= 9000 * HEADROOM, f"AGENTS.md + .agents/stack.md: {size} characters"


def test_stack_ci_holds_no_required_list(project: Path) -> None:
    """stack-ci.yml is reusable, and base-ci's `ci` is the only required check (template-base 0001)."""
    ci = yaml.safe_load((project / ".github/workflows/stack-ci.yml").read_text())
    assert list(ci[True]) == ["workflow_call"]  # `on:` parses as True
    assert "concurrency" not in ci


# Each of ruff's default `include` globs as the pre-commit (identify) tag that selects those files.
# None: a settings file, which neither hook needs to be handed.
RUFF_GLOB_TAG = {"*.py": "python", "*.pyi": "pyi", "*.ipynb": "jupyter", "*.md": "markdown",
                 "**/pyproject.toml": None, "**/ruff.toml": None, "**/.ruff.toml": None}  # fmt: skip


def test_ruff_hooks_cover_what_ci_checks(project: Path) -> None:
    """CI runs ruff over the whole repository, so ruff's `include` picks the files; each pre-commit
    hook must be handed the same types, or a commit passes its hooks and fails CI (a Python sketch
    in a design record's Markdown: ruff formats code blocks in *.md, it doesn't lint them)."""
    steps = yaml.safe_load((project / ".github/workflows/stack-ci.yml").read_text())["jobs"]["test"]["steps"]
    assert {"uv run ruff check", "uv run ruff format --check"} <= {s.get("run") for s in steps}
    settings = run(project, "uv", "run", "ruff", "check", "--show-settings")  # format shares it
    assert settings.returncode == 0, settings.stderr
    block = re.search(r"^file_resolver\.include = \[(.*?)\]", settings.stdout, re.M | re.S)
    assert block, settings.stdout
    globs = re.findall(r'"([^"]+)"', block[1])
    unknown = set(globs) - set(RUFF_GLOB_TAG)
    assert not unknown, f"ruff now includes {unknown}: map them in RUFF_GLOB_TAG and widen the hooks"
    tags = {RUFF_GLOB_TAG[g] for g in globs} - {None}
    hooks = {h["id"]: h for r in yaml.safe_load((project / ".pre-commit-config.yaml").read_text())["repos"]
             for h in r["hooks"]}  # fmt: skip
    for hook, needs in (("ruff-format", tags), ("ruff-check", tags - {"markdown"})):
        assert "--force-exclude" in hooks[hook]["entry"].split(), hook
        assert needs <= set(hooks[hook]["types_or"]), f"{hook} misses {needs - set(hooks[hook]['types_or'])}"


def test_release_never_names_the_container_overlay(project: Path) -> None:
    """The stack's release workflow is `Release`, which template-container follows; it never calls it."""
    release = (project / ".github/workflows/python-release.yml").read_text()
    assert yaml.safe_load(release)["name"] == "Release"
    assert "uses: ./.github/workflows/" not in release  # calls nothing; container-build follows it


def test_container_contrib_needs_the_container_overlay(base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """docker or k8s manifests come from template-container: without it, the checks say so."""
    project = render(base_src, python_src, tmp_path / "p", kind="service", container_image=True, contrib=["docker"])
    result = checks(project)
    assert result.returncode != 0 and "template-container isn't applied" in result.stdout, result.stdout


def update(project: Path, ref: str) -> None:
    sh("uvx", "--from", "copier>=9.19,<10", "copier", "update", "-a", ".copier-answers.stack-python.yml", "--trust",
       "--skip-tasks", "--defaults", "--conflict", "inline", "--vcs-ref", ref, cwd=project)  # fmt: skip


def test_update_is_a_no_op(base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """`copier update` from the same version changes nothing: every file is stable under its answers."""
    project = render(base_src, python_src, tmp_path / "p", kind="service", container_image=False, contrib=["systemd"])
    update(project, "v1.0.0")
    assert sh("git", "status", "--porcelain", cwd=project) == ""


def test_update_keeps_base_values(base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """A real update (v1.0.0 -> v1.0.1) renders base's values, not blanks, though Copier replays both
    versions in a directory without base's answers file; a project edit survives it."""
    project = render(base_src, python_src, tmp_path / "p", kind="cli", container_image=False)
    with (project / "src/demo/__init__.py").open("a") as f:
        f.write("# a project edit\n")
    commit(project)
    newer = tmp_path / "newer"
    shutil.copytree(python_src, newer)
    (newer / "template/CONTRIBUTING.md.jinja").write_text(
        (newer / "template/CONTRIBUTING.md.jinja").read_text() + "\nA newer line.\n"
    )
    sh(*GIT, "commit", "-qam", "newer", cwd=newer)
    sh("git", "tag", "v1.0.1", cwd=newer)
    answers = project / ".copier-answers.stack-python.yml"
    answers.write_text(answers.read_text().replace(str(python_src), str(newer)))
    commit(project)
    update(project, "v1.0.1")
    status = sh("git", "status", "--porcelain", cwd=project)
    assert sorted(line[3:] for line in status.splitlines()) == [".copier-answers.stack-python.yml", "CONTRIBUTING.md"]
    assert "A newer line." in (project / "CONTRIBUTING.md").read_text()
    assert "# a project edit" in (project / "src/demo/__init__.py").read_text()
    assert "<<<<<<<" not in sh("git", "diff", cwd=project)
    assert 'name = "demo"' in (project / "pyproject.toml").read_text()


def test_base_update_then_overlay_update(base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """Base v2.0.0 -> v2.0.1 with a changed answer, then this overlay: the new answer reaches its files
    (template-base's tests/test_update.py, for a real overlay)."""
    src = python_src
    project = render(base_src, src, tmp_path / "p", kind="cli", container_image=False)
    newer_base = tmp_path / "newer-base"
    shutil.copytree(base_src, newer_base)
    claude = newer_base / "template/CLAUDE.md.jinja"
    claude.write_text(claude.read_text().replace("@AGENTS.md", "@AGENTS.md\n", 1))
    sh(*GIT, "commit", "-qam", "newer", cwd=newer_base)
    sh("git", "tag", "v2.0.1", cwd=newer_base)
    base_answers = project / ".copier-answers.base.yml"
    base_answers.write_text(base_answers.read_text().replace(str(base_src), str(newer_base)))
    commit(project)
    sh("uvx", "--from", "copier>=9.19,<10", "copier", "update", "-a", ".copier-answers.base.yml", "--trust",
       "--skip-tasks", "--defaults", "--conflict", "inline", "--vcs-ref", "v2.0.1", "-d",
       "description=A changed description", cwd=project)  # fmt: skip
    commit(project)
    newer = tmp_path / "newer"
    shutil.copytree(src, newer)
    contributing = newer / "template/CONTRIBUTING.md.jinja"
    contributing.write_text(contributing.read_text() + "\nA newer line.\n")
    sh(*GIT, "commit", "-qam", "newer", cwd=newer)
    sh("git", "tag", "v1.0.1", cwd=newer)
    answers = project / ".copier-answers.stack-python.yml"
    answers.write_text(answers.read_text().replace(str(src), str(newer)))
    commit(project)
    update(project, "v1.0.1")
    assert "A changed description" in (project / "README.md").read_text()
    recorded = yaml.safe_load(answers.read_text())["base_answers"]
    assert recorded["description"] == "A changed description"
    assert "<<<<<<<" not in sh("git", "diff", cwd=project)
    assert checks(commit(project)).returncode == 0


# Outside the Basic Multilingual Plane (💡), CJK, a quote and a backslash: `tojson` wrote the emoji
# as a surrogate pair, which YAML reads back as two characters and TOML rejects.
UNICODE = 'Ideas 💡 in 漢字, with a "quote" and a back\\slash'


def test_unicode_description(base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """Any Unicode in base's description renders: the recorded base answers match base's file (no
    "stale" error), pyproject.toml holds it verbatim, and the project passes its Definition of done."""
    project = render(base_src, python_src, tmp_path / "demo", base={"description": UNICODE}, kind="cli")
    recorded = yaml.safe_load((project / ".copier-answers.stack-python.yml").read_text())["base_answers"]
    assert recorded["description"] == UNICODE
    assert tomllib.loads((project / "pyproject.toml").read_text())["project"]["description"] == UNICODE
    result = checks(project)
    assert result.returncode == 0, result.stdout + result.stderr
    for cmd in DOD:
        result = run(project, *cmd)
        assert result.returncode == 0, f"{' '.join(cmd)}:\n{result.stdout}\n{result.stderr}"


def description_of(length: int) -> str:
    """Words of a sentence, cut to exactly `length` characters (ending on a letter)."""
    words = "Boundary description words that wrap at the docstring edge".split()
    text = " ".join(words * (length // len(" ".join(words)) + 1))[:length]
    return text[:-1] + "x" if text.endswith(" ") else text


@pytest.mark.parametrize("length", [94, 95, 96, 120])
def test_description_length(length: int, base_src: Path, python_src: Path, tmp_path: Path) -> None:
    """The package docstring and the stdlib-cli program's wrap the description at 94: with its six
    quote characters, a one-line docstring stays within ruff's 100 (E501) at any length."""
    description = description_of(length)
    assert len(description) == length
    project = render(base_src, python_src, tmp_path / "demo", base={"description": description}, kind="stdlib-cli")
    assert description.split()[0] in (project / "src/demo/__init__.py").read_text()
    assert description.split()[0] in (project / "src/demo/demo.py").read_text()
    for cmd in [("uv", "run", "ruff", "check"), ("uv", "run", "ruff", "format", "--check")]:
        result = run(project, *cmd)
        assert result.returncode == 0, f"{' '.join(cmd)}:\n{result.stdout}\n{result.stderr}"


FAKE_GH ="""#!/bin/sh
# gh pr view prints the body in $FAKE_BODY; gh pr edit records its arguments and stdin in $FAKE_EDIT.
case "$1 $2" in
  "pr view") cat "$FAKE_BODY" ;;
  "pr edit") { echo "$*"; cat; } > "$FAKE_EDIT" ;;
  *) echo "fake gh: unexpected $*" >&2; exit 2 ;;
esac
"""

# release-please-action's pr output, as it sets it when it opens or updates a Release PR.
RELEASE_PR = json.dumps({"headBranchName": "release-please--branches--main", "baseBranchName": "main", "number": 7,
                         "title": "chore(main): release 1.2.0", "body": "", "labels": [], "files": []})  # fmt: skip


@pytest.mark.parametrize(("body", "edited"), [
    ("* drop the old flag ([1279ede](https://github.com/o/r/commit/1279ede)), closes [#35](https://github.com/o/r/issues/35)",
     "* drop the old flag ([1279ede](https://github.com/o/r/commit/1279ede)), refs [#35](https://github.com/o/r/issues/35)"),
    ("* drop the old flag ([1279ede](https://github.com/o/r/commit/1279ede))", None),
], ids=["closes", "no-closes"])  # fmt: skip
def test_release_pr_never_closes_issues(project: Path, tmp_path: Path, body: str, edited: str | None) -> None:
    """release-please 17.6.0 lists footer issues as ", closes" in the Release PR body: the step after
    it, run as Actions runs it with a fake gh, says ", refs" instead, and edits the PR only when that changes it."""
    steps = yaml.safe_load((project / ".github/workflows/python-release.yml").read_text())["jobs"]["release-please"]["steps"]
    ids = [s.get("id") for s in steps]
    (guard,) = [s for s in steps if s.get("name") == "Keep the Release PR from closing issues"]
    assert steps.index(guard) == ids.index("release") + 1
    assert guard["if"] == "steps.release.outputs.pr != ''"
    assert guard["env"]["PR_JSON"] == "${{ steps.release.outputs.pr }}"
    assert guard["env"]["GH_TOKEN"] == "${{ steps.app-token.outputs.token || github.token }}"
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "gh").write_text(FAKE_GH)
    (bin_ / "gh").chmod(0o755)
    (tmp_path / "step.sh").write_text(guard["run"])
    (tmp_path / "body.md").write_text(body + "\n")
    env = {**os.environ, "PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}", "PR_JSON": RELEASE_PR, "GITHUB_REPOSITORY": "o/r",
           "FAKE_BODY": str(tmp_path / "body.md"), "FAKE_EDIT": str(tmp_path / "edit.txt")}  # fmt: skip
    result = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(tmp_path / "step.sh")],
                            env=env, capture_output=True, text=True)  # fmt: skip
    assert result.returncode == 0, result.stdout + result.stderr
    if edited is None:
        assert not (tmp_path / "edit.txt").exists()
    else:
        assert (tmp_path / "edit.txt").read_text() == f"pr edit 7 -R o/r --body-file -\n{edited}\n"


def test_release_never_parses_an_empty_output(project: Path) -> None:
    """release-please sets no pr output on a push that opens or updates no Release PR, and Actions evaluates a
    step's env (and with) even when its if: skips it: fromJSON on that empty output fails the whole run. Every
    fromJSON on a step or job output must sit behind `<output> &&`, and the Release PR step reads the raw output."""
    text = (project / ".github/workflows/python-release.yml").read_text()
    for expr in re.findall(r"\$\{\{(.*?)\}\}", text):
        for arg in re.findall(r"fromJSON\(\s*([^)]*?)\s*\)", expr):
            if re.fullmatch(r"(steps|needs)\.[\w-]+\.outputs\.[\w-]+", arg):
                assert f"{arg} && fromJSON({arg})" in expr, f"unguarded fromJSON on an output that can be empty: {expr}"
    steps = yaml.safe_load(text)["jobs"]["release-please"]["steps"]
    (guard,) = [s for s in steps if s.get("name") == "Keep the Release PR from closing issues"]
    assert guard["if"] == "steps.release.outputs.pr != ''"
    # With pr empty, PR_JSON evaluates to "" without error and if: skips the run script.
    assert all("fromJSON" not in str(v) for v in guard["env"].values())
