<#
.SYNOPSIS
Raises the version of Plumbline and commits the change.
.DESCRIPTION
Changes the version in pyproject.toml and uv.lock, and in USER_AGENT in .env and desktop.env.
In docs/release-notes.md, the heading "Unreleased" becomes the new version with today's date.
.PARAMETER Part
The number to raise: major, minor or patch.
.PARAMETER Version
An exact version, such as 1.0.0, instead of a part.
.PARAMETER NoCommit
Changes the files without a commit.
.PARAMETER DryRun
Shows the new version and changes nothing.
.EXAMPLE
scripts\bump-version.ps1 minor
.EXAMPLE
scripts\bump-version.ps1 -Version 1.0.0
#>
[CmdletBinding(DefaultParameterSetName = "Part")]
param(
    [Parameter(ParameterSetName = "Part", Position = 0)]
    [ValidateSet("major", "minor", "patch")]
    [string]$Part = "patch",
    [Parameter(ParameterSetName = "Version", Mandatory)]
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string]$Version,
    [switch]$NoCommit,
    [switch]$DryRun
)
. "$PSScriptRoot\common.ps1"
Push-Location $Root
try {
    $old = [version](Get-ProjectVersion)
    if (-not $Version) {
        $Version = switch ($Part) {
            "major" { "$($old.Major + 1).0.0" }
            "minor" { "$($old.Major).$($old.Minor + 1).0" }
            "patch" { "$($old.Major).$($old.Minor).$($old.Build + 1)" }
        }
    }
    if ([version]$Version -le $old) { throw "$Version is not newer than $old." }
    Write-Host "Version $old -> $Version"
    Write-Host "Release notes:`n$(Get-ReleaseNotes Unreleased)`n"
    if ($DryRun) { return }

    $new = [version]$Version
    $agent = '(?m)^(PATERA_HTTP_SENDER__USER_AGENT=Plumbline/)[\d.]+', "`${1}$($new.Major).$($new.Minor)"
    $today = (Get-Date).ToString("d MMMM yyyy", [cultureinfo]::InvariantCulture)
    $changes = [ordered]@{
        "pyproject.toml"        = '(?m)^(version = ")[\d.]+', "`${1}$Version"
        "uv.lock"               = '(?m)^(name = "plumbline"\r?\nversion = ")[\d.]+', "`${1}$Version"
        ".env"                  = $agent
        "desktop.env"           = $agent
        "docs/release-notes.md" = '(?m)^## Unreleased\b[^\r\n]*', "## $Version <small>$today</small> { #$Version }"
    }
    $files = @($changes.Keys)

    # The commit must not take along other work in these files.
    if (-not $NoCommit) {
        $edited = git status --porcelain -- $files
        if ($LASTEXITCODE -ne 0) { throw "git status failed." }
        if ($edited) { throw "Commit your changes in these files first, or use -NoCommit:`n$($edited -join "`n")" }
    }

    # Every file is checked before the first one is written.
    $texts = [ordered]@{}
    foreach ($file in $files) {
        $pattern, $replacement = $changes[$file]
        $text = [IO.File]::ReadAllText((Join-Path $Root $file))
        if ($text -notmatch $pattern) { throw "The version was not found in $file." }
        $texts[$file] = [regex]::new($pattern).Replace($text, $replacement, 1)
    }
    foreach ($file in $files) { [IO.File]::WriteAllText((Join-Path $Root $file), $texts[$file]) }

    if (-not $NoCommit) {
        Invoke-Program git (@("commit", "--quiet", "-m", "Raise the version to $Version", "--") + $files)
    }
}
finally { Pop-Location }
