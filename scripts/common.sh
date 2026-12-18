# shellcheck shell=bash
# Shared by the shell scripts in this folder, which load it at their start.
# The PowerShell scripts have the same helpers in common.ps1.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Runs a program and stops the script when it fails. With DRY_RUN=1 it only shows the command.
run() {
    printf '\033[36m> %s\033[0m\n' "$*"
    if [[ "${DRY_RUN:-0}" == 1 ]]; then return; fi
    "$@"
}

fail() {
    printf '\033[31m%s\033[0m\n' "$*" >&2
    exit 1
}

# The version in pyproject.toml.
project_version() {
    local version
    version="$(sed -nE 's/^version = "([0-9]+\.[0-9]+\.[0-9]+)".*/\1/p' "$ROOT/pyproject.toml" | head -n 1)"
    [[ -n "$version" ]] || fail "There is no version such as 1.2.3 in pyproject.toml."
    echo "$version"
}

# The system the build is for: windows, macos or linux.
platform() {
    case "$(uname -s)" in
        Darwin) echo macos ;;
        Linux) echo linux ;;
        MINGW* | MSYS* | CYGWIN*) echo windows ;;
        *) fail "Plumbline is not built on $(uname -s)." ;;
    esac
}

# The processor the build is for: x86_64 or arm64.
architecture() {
    case "$(uname -m)" in
        x86_64 | amd64) echo x86_64 ;;
        arm64 | aarch64) echo arm64 ;;
        *) uname -m ;;
    esac
}

# The file that build.sh makes on this system, for the version in pyproject.toml.
release_file() {
    local version
    version="$(project_version)"
    case "$(platform)" in
        windows) echo "$ROOT/dist/installer/PlumblineSetup-$version.exe" ;;
        macos) echo "$ROOT/dist/installer/Plumbline-$version-macos-$(architecture).dmg" ;;
        linux) echo "$ROOT/dist/installer/Plumbline-$version-linux-$(architecture).tar.gz" ;;
    esac
}

# The text below a heading such as "0.2.1" or "Unreleased" in the release notes.
release_notes() {
    local notes
    notes="$(HEADING="$1" perl -0777 -ne '
        s/\r\n/\n/g;
        my $heading = quotemeta $ENV{HEADING};
        if (/^## $heading(?![\w.])[^\n]*\n(.*?)(?=^## |\z)/ms) { my $text = $1; $text =~ s/^\s+|\s+$//g; print $text }
    ' "$ROOT/docs/release-notes.md")"
    [[ -n "$notes" ]] || fail "Describe the changes below the heading '## $1' in docs/release-notes.md first, and commit it."
    echo "$notes"
}
