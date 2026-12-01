#!/usr/bin/env bash
# Template-owned: template-python. The System packages step of stack-ci.yml's Test and Integration
# jobs: the apt packages contrib/system-packages.txt (project-owned) lists for the job, by list name
# (`build`, or `build runtime`). None listed: nothing to do, on any runner.
#
# - GitHub-hosted: installs them with apt-get and sudo; skips where either can't run.
# - Self-hosted (CI_RUNNER, template-base decision 0009): installs nothing, since the runner has no
#   sudo and one job's install must not become another's tool. With apt-get, each package must
#   already be installed (by the runner's admin), and the step fails naming the missing ones.
#   Without apt-get, it can't tell what is installed (dpkg there is no evidence), so any listed
#   package fails the step.
#
# Usage: scripts/system-packages.sh build [runtime]
set -euo pipefail
cd "$(dirname "$0")/.."

[ "$#" -gt 0 ] || { echo "usage: scripts/system-packages.sh build [runtime]" >&2; exit 2; }
lists="$*"
pattern="^($(printf '%s' "$lists" | tr ' ' '|')):"
read -r -a packages <<< "$(sed -nE "s/${pattern}//p" contrib/system-packages.txt | tr '\n' ' ')"

if [ "${#packages[@]}" -eq 0 ]; then
    echo "system packages: none listed for $lists"
    exit 0
fi

if [ "${RUNNER_ENVIRONMENT:-}" = "github-hosted" ]; then
    if command -v apt-get > /dev/null && sudo -n true 2> /dev/null; then
        sudo apt-get update
        sudo apt-get install -y --no-install-recommends "${packages[@]}"
    fi
    exit 0
fi

if ! command -v apt-get > /dev/null; then
    echo "::error::contrib/system-packages.txt lists packages for this job (${packages[*]}), and this self-hosted runner has no apt-get, so nothing can show they are installed. Leave the CI_RUNNER variable unset for this repository, or hold the template update until its runner can provide them."
    exit 1
fi

missing=()
for package in "${packages[@]}"; do
    if [ "$(dpkg-query -W -f='${Status}' "$package" 2> /dev/null || true)" != "install ok installed" ]; then
        missing+=("$package")
    fi
done
if [ "${#missing[@]}" -gt 0 ]; then
    echo "::error::Not installed on this self-hosted runner: ${missing[*]}. The job installs nothing there (no sudo): the runner's admin installs them, or leave the CI_RUNNER variable unset for this repository."
    exit 1
fi
echo "system packages: all installed (${packages[*]})"
