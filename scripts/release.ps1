<#
.SYNOPSIS
Publishes the current version of Plumbline on GitHub.
.DESCRIPTION
Checks the repository and the release notes, runs the tests, asks for confirmation,
pushes main and then the tag vX.Y.Z. The tag starts the workflow "Release" on GitHub
(.github/workflows/release.yml): it builds Plumbline on Windows, macOS and Linux,
creates the release vX.Y.Z with the builds and this version's part of
docs/release-notes.md, and publishes the documentation of the version.
.PARAMETER SkipTests
Releases without running the tests here first. GitHub runs them anyway.
.PARAMETER DryRun
Makes the checks and shows what would run. Pushes nothing.
.EXAMPLE
scripts\release.ps1 -DryRun
.EXAMPLE
scripts\release.ps1
#>
[CmdletBinding()]
param([switch]$SkipTests, [switch]$DryRun)
. "$PSScriptRoot\common.ps1"
Push-Location $Root
try {
    $version = Get-ProjectVersion
    $tag = "v$version"
    # Stops when the notes of this version are missing.
    Get-ReleaseNotes $version | Out-Null

    # The release must hold exactly what is committed on main.
    if ((git branch --show-current) -ne "main") { throw "Switch to the branch main first." }
    if (git status --porcelain) { throw "Commit or stash your changes first. See: git status" }
    Invoke-Program git fetch, --quiet, origin, main
    git merge-base --is-ancestor origin/main HEAD
    if ($LASTEXITCODE -ne 0) { throw "main on GitHub has commits that are not here. Run: git pull" }
    $published = git ls-remote --tags origin "refs/tags/$tag"
    if ($LASTEXITCODE -ne 0) { throw "The tags on GitHub could not be read." }
    if ($published) { throw "$tag is already on GitHub. Raise the version first: scripts\bump-version.ps1" }
    git rev-parse --quiet --verify "refs/tags/$tag" | Out-Null
    if ($LASTEXITCODE -eq 0) { throw "The tag $tag exists here but not on GitHub. Delete it first: git tag -d $tag" }

    if (-not $SkipTests) { Invoke-Program uv run, pytest, -q -DryRun:$DryRun }

    $url = (git remote get-url origin) -replace '\.git$', ''
    if (-not $DryRun) {
        $answer = Read-Host "Push main and release $tag on ${url}? (y/N)"
        if ($answer -ne "y") { Write-Host "Nothing was pushed or released."; return }
    }
    Invoke-Program git push, origin, main -DryRun:$DryRun
    Invoke-Program git tag, --annotate, $tag, --message, "Plumbline $version" -DryRun:$DryRun
    Invoke-Program git push, origin, $tag -DryRun:$DryRun
    Write-Host "GitHub builds and publishes the release now. Follow it on $url/actions" -ForegroundColor Green
}
finally { Pop-Location }
