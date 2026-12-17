<#
.SYNOPSIS
Publishes the current version of Plumbline on GitHub.
.DESCRIPTION
Checks the repository, builds the installer, asks for confirmation, pushes main and
creates the release vX.Y.Z with PlumblineSetup-X.Y.Z.exe and its part of
docs/release-notes.md.

The release is created with the GitHub CLI (winget install GitHub.cli, then
gh auth login). Without it, the script opens the filled-in release page, and you add
the installer and publish there.
.PARAMETER SkipBuild
Uses the installer that is already in dist\installer.
.PARAMETER SkipTests
Builds without running the tests.
.PARAMETER Draft
Creates the release as a draft, to look at before you publish it. Needs the GitHub CLI.
.PARAMETER DryRun
Makes the checks and shows what would run. Builds, pushes and publishes nothing.
.EXAMPLE
scripts\release.ps1 -DryRun
.EXAMPLE
scripts\release.ps1
#>
[CmdletBinding()]
param([switch]$SkipBuild, [switch]$SkipTests, [switch]$Draft, [switch]$DryRun)
. "$PSScriptRoot\common.ps1"
Push-Location $Root
try {
    $version = Get-ProjectVersion
    $tag = "v$version"
    $installer = Get-Installer
    # On GitHub, the links must lead to the documentation of this version.
    $site = "https://plumbline.markosterk.com/$version"
    $notes = (Get-ReleaseNotes $version) -replace '\]\((?!\w+:)([^)#]+?)(/index)?\.md(#[^)]*)?\)', "]($site/`$1/`$3)"

    # The release must hold exactly what is committed on main.
    if ((git branch --show-current) -ne "main") { throw "Switch to the branch main first." }
    if (git status --porcelain) { throw "Commit or stash your changes first. See: git status" }
    Invoke-Program git fetch, --quiet, origin, main
    git merge-base --is-ancestor origin/main HEAD
    if ($LASTEXITCODE -ne 0) { throw "main on GitHub has commits that are not here. Run: git pull" }
    $published = git ls-remote --tags origin "refs/tags/$tag"
    if ($LASTEXITCODE -ne 0) { throw "The tags on GitHub could not be read." }
    if ($published) { throw "$tag is already on GitHub. Raise the version first: scripts\bump-version.ps1" }

    $gh = [bool](Get-Command gh -ErrorAction SilentlyContinue)
    if ($gh) {
        Invoke-Program gh auth, status
    }
    elseif ($Draft) { throw "-Draft needs the GitHub CLI: winget install GitHub.cli" }

    if ($SkipBuild) {
        if (-not (Test-Path $installer)) { throw "There is no installer of $version yet. Run without -SkipBuild." }
    }
    elseif ($DryRun) { Write-Host "> scripts\build.ps1" -ForegroundColor Cyan }
    else {
        & "$PSScriptRoot\build.ps1" -SkipTests:$SkipTests
        # A build can change files, for example uv.lock.
        if (git status --porcelain) { throw "The build changed files. Commit them first. See: git status" }
    }

    $commit = git rev-parse HEAD
    $url = (git remote get-url origin) -replace '\.git$', ''
    if (-not $DryRun) {
        $answer = Read-Host "Push main and release $tag on ${url}? (y/N)"
        if ($answer -ne "y") { Write-Host "Nothing was pushed or released."; return }
    }
    Invoke-Program git push, origin, main -DryRun:$DryRun

    if ($gh) {
        $arguments = "release", "create", $tag, $installer, "--target", $commit,
            "--title", "Plumbline $version", "--notes-file", "dist\release-notes.md"
        if ($Draft) { $arguments += "--draft" }
        if (-not $DryRun) { [IO.File]::WriteAllText("$Root\dist\release-notes.md", $notes) }
        Invoke-Program gh $arguments -DryRun:$DryRun
        return
    }
    $page = "$url/releases/new?tag=$tag&target=main&title=Plumbline%20$version&body="
    # Windows does not open addresses of more than about 2000 characters.
    $body = [uri]::EscapeDataString($notes)
    if ($page.Length + $body.Length -gt 2000) {
        $body = [uri]::EscapeDataString("[Release notes]($site/release-notes/#$version)")
    }
    $page += $body
    Write-Host "The GitHub CLI is not installed, so the release is finished in the browser:"
    Write-Host "  $page"
    Write-Host "  Add $installer, then choose Publish release."
    if (-not $DryRun) {
        Start-Process $page
        Start-Process explorer.exe "/select,`"$installer`""
    }
}
finally { Pop-Location }
