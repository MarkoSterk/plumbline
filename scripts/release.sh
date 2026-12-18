#!/usr/bin/env bash
# Publishes the current version of Plumbline on GitHub.
#
# Checks the repository and the release notes, runs the tests, asks for
# confirmation, pushes main and then the tag vX.Y.Z. The tag starts the workflow
# "Release" on GitHub (.github/workflows/release.yml): it builds Plumbline on
# Windows, macOS and Linux, creates the release vX.Y.Z with the builds and this
# version's part of docs/release-notes.md, and publishes the documentation of the version.
#
# Usage: scripts/release.sh [--skip-tests] [--dry-run]
#   --skip-tests  releases without running the tests here first (GitHub runs them anyway)
#   --dry-run     makes the checks and shows what would run; pushes nothing

# shellcheck source=scripts/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

skip_tests=0
for argument in "$@"; do
    case "$argument" in
        --skip-tests) skip_tests=1 ;;
        --dry-run) DRY_RUN=1 ;;
        -h | --help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) fail "Unknown option: $argument. See: scripts/release.sh --help" ;;
    esac
done

cd "$ROOT"
version="$(project_version)"
tag="v$version"
# Stops when the notes of this version are missing.
release_notes "$version" > /dev/null

# The release must hold exactly what is committed on main.
[[ "$(git branch --show-current)" == main ]] || fail "Switch to the branch main first."
[[ -z "$(git status --porcelain)" ]] || fail "Commit or stash your changes first. See: git status"
DRY_RUN=0 run git fetch --quiet origin main
git merge-base --is-ancestor origin/main HEAD || fail "main on GitHub has commits that are not here. Run: git pull"
published="$(git ls-remote --tags origin "refs/tags/$tag")" || fail "The tags on GitHub could not be read."
[[ -z "$published" ]] || fail "$tag is already on GitHub. Raise the version first: scripts/bump-version.sh"
if git rev-parse --quiet --verify "refs/tags/$tag" > /dev/null; then
    fail "The tag $tag exists here but not on GitHub. Delete it first: git tag -d $tag"
fi

if [[ "$skip_tests" == 0 ]]; then run uv run pytest -q; fi

url="$(git remote get-url origin)"
url="${url%.git}"
if [[ "${DRY_RUN:-0}" != 1 ]]; then
    read -r -p "Push main and release $tag on $url? (y/N) " answer
    if [[ "$answer" != y ]]; then echo "Nothing was pushed or released."; exit 0; fi
fi
run git push origin main
run git tag --annotate "$tag" --message "Plumbline $version"
run git push origin "$tag"
printf '\033[32mGitHub builds and publishes the release now. Follow it on %s/actions\033[0m\n' "$url"
