#!/usr/bin/env bash
# Raises the version of Plumbline and commits the change.
#
# Changes the version in pyproject.toml and uv.lock, and in USER_AGENT in .env and
# desktop.env. In docs/release-notes.md, the heading "Unreleased" becomes the new
# version with today's date.
#
# Usage: scripts/bump-version.sh [major|minor|patch] [--version X.Y.Z] [--no-commit] [--dry-run]
#   major|minor|patch  the number to raise (patch if you name none)
#   --version X.Y.Z    an exact version, such as 1.0.0, instead of a part
#   --no-commit        changes the files without a commit
#   --dry-run          shows the new version and changes nothing

# shellcheck source=scripts/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

part="patch"
version=""
commit=1
dry_run=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        major | minor | patch) part="$1" ;;
        --version) [[ $# -ge 2 ]] || fail "--version needs a version, such as 1.0.0."; version="$2"; shift ;;
        --no-commit) commit=0 ;;
        --dry-run) dry_run=1 ;;
        -h | --help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) fail "Unknown option: $1. See: scripts/bump-version.sh --help" ;;
    esac
    shift
done

cd "$ROOT"
old="$(project_version)"
IFS=. read -r major minor patch <<< "$old"
if [[ -z "$version" ]]; then
    case "$part" in
        major) version="$((major + 1)).0.0" ;;
        minor) version="$major.$((minor + 1)).0" ;;
        patch) version="$major.$minor.$((patch + 1))" ;;
    esac
fi
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "$version is not a version such as 1.0.0."
newest="$(printf '%s\n%s\n' "$old" "$version" | sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1)"
[[ "$version" != "$old" && "$newest" == "$version" ]] || fail "$version is not newer than $old."

echo "Version $old -> $version"
printf 'Release notes:\n%s\n\n' "$(release_notes Unreleased)"
if [[ "$dry_run" == 1 ]]; then exit 0; fi

IFS=. read -r major minor patch <<< "$version"
today="$(LC_ALL=C date +"%-d %B %Y")"
agent='s/^(PATERA_HTTP_SENDER__USER_AGENT=Plumbline\/)[\d.]+/${1}'"$major.$minor"'/m'
files=(pyproject.toml uv.lock .env desktop.env docs/release-notes.md)
patterns=(
    's/^(version = ")[\d.]+/${1}'"$version"'/m'
    's/^(name = "plumbline"\r?\nversion = ")[\d.]+/${1}'"$version"'/m'
    "$agent"
    "$agent"
    's/^## Unreleased\b[^\r\n]*/## '"$version"' <small>'"$today"'<\/small> { #'"$version"' }/m'
)

# The commit must not take along other work in these files.
if [[ "$commit" == 1 ]]; then
    edited="$(git status --porcelain -- "${files[@]}")"
    [[ -z "$edited" ]] || fail "Commit your changes in these files first, or use --no-commit:"$'\n'"$edited"
fi

# Every file is checked before the first one is written.
staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT
for i in "${!files[@]}"; do
    file="${files[$i]}"
    mkdir -p "$staging/$(dirname "$file")"
    PATTERN="${patterns[$i]}" perl -0777 -pe '
        # The number of replacements: a patch release leaves USER_AGENT as it is.
        my $found = eval "\$_ =~ $ENV{PATTERN}";
        die $@ if $@;
        $found or die "The version was not found.\n";
    ' "$file" > "$staging/$file" || fail "The version was not found in $file."
done
for file in "${files[@]}"; do cat "$staging/$file" > "$file"; done

if [[ "$commit" == 1 ]]; then
    run git commit --quiet -m "Raise the version to $version" -- "${files[@]}"
fi
