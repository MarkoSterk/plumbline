#!/usr/bin/env bash
# Runs the tests and builds Plumbline for the system it runs on, in dist/installer:
#
#   Windows  PlumblineSetup-X.Y.Z.exe, the installer (needs Inno Setup; run it in Git Bash)
#   macOS    Plumbline-X.Y.Z-macos-<processor>.dmg, with Plumbline.app
#   Linux    Plumbline-X.Y.Z-linux-<processor>.tar.gz, with the folder Plumbline
#
# PyInstaller only builds for the system it runs on. GitHub builds all of them
# for a release (.github/workflows/release.yml). Needs uv.
#
# Usage: scripts/build.sh [--skip-tests]

# shellcheck source=scripts/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

skip_tests=0
for argument in "$@"; do
    case "$argument" in
        --skip-tests) skip_tests=1 ;;
        -h | --help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) fail "Unknown option: $argument. See: scripts/build.sh --help" ;;
    esac
done

cd "$ROOT"
version="$(project_version)"
system="$(platform)"
result="$(release_file)"

if [[ "$skip_tests" == 0 ]]; then run uv run pytest -q; fi

if [[ "$system" == windows ]]; then
    run uv run patera cli installer:build
else
    run uv run patera cli desktop:package
    mkdir -p "$(dirname "$result")"
    rm -f "$result"
    if [[ "$system" == macos ]]; then
        # The disk image shows the app next to a link to Applications, to drag it there.
        staging="$ROOT/build/dmg"
        rm -rf "$staging"
        mkdir -p "$staging"
        run ditto dist/desktop/Plumbline.app "$staging/Plumbline.app"
        ln -s /Applications "$staging/Applications"
        run hdiutil create -quiet -volname "Plumbline $version" -srcfolder "$staging" -fs HFS+ -format UDZO "$result"
        rm -rf "$staging"
    else
        run tar -czf "$result" -C dist/desktop Plumbline
    fi
fi

[[ -f "$result" ]] || fail "The build did not make $result."
printf '\033[32mPlumbline %s: %s\033[0m\n' "$version" "$result"
