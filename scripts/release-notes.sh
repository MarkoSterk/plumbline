#!/usr/bin/env bash
# Prints the release notes of a version for its GitHub release: the part of
# docs/release-notes.md below the version's heading, with the links to other
# pages leading to the documentation of that version.
# The workflow "Release" uses it.
#
# Usage: scripts/release-notes.sh [X.Y.Z]   (the version in pyproject.toml if you name none)

# shellcheck source=scripts/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

version="${1:-$(project_version)}"
notes="$(release_notes "$version")"
# docs/guide/install.md#update -> https://plumbline.markosterk.com/X.Y.Z/guide/install/#update
SITE="https://plumbline.markosterk.com/$version" perl -pe '
    s{\]\((?!\w+:)([^)#]+?)(/index)?\.md(#[^)]*)?\)}{"]($ENV{SITE}/$1/" . ($3 // "") . ")"}ge
' <<< "$notes"
