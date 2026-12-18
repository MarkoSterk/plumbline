<#
.SYNOPSIS
Runs the tests and builds Plumbline for the system it runs on.
.DESCRIPTION
The result is in dist\installer:

  Windows  PlumblineSetup-X.Y.Z.exe, the installer (needs Inno Setup)
  macOS    Plumbline-X.Y.Z-macos-<processor>.dmg, with Plumbline.app
  Linux    Plumbline-X.Y.Z-linux-<processor>.tar.gz, with the folder Plumbline

PyInstaller only builds for the system it runs on. GitHub builds all of them for a
release (.github/workflows/release.yml). Needs uv; on macOS and Linux, PowerShell 7.
.PARAMETER SkipTests
Builds without running the tests.
.EXAMPLE
scripts\build.ps1
#>
[CmdletBinding()]
param([switch]$SkipTests)
. "$PSScriptRoot\common.ps1"
Push-Location $Root
try {
    $version = Get-ProjectVersion
    $system = Get-Platform
    $result = Get-ReleaseFile
    if (-not $SkipTests) { Invoke-Program uv run, pytest, -q }

    if ($system -eq "windows") {
        Invoke-Program uv run, patera, cli, installer:build
    }
    else {
        Invoke-Program uv run, patera, cli, desktop:package
        New-Item -ItemType Directory -Force (Split-Path $result) | Out-Null
        Remove-Item -Force -ErrorAction SilentlyContinue $result
        if ($system -eq "macos") {
            # The disk image shows the app next to a link to Applications, to drag it there.
            $staging = Join-Path $Root "build/dmg"
            Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $staging
            New-Item -ItemType Directory -Force $staging | Out-Null
            Invoke-Program ditto -Arguments "dist/desktop/Plumbline.app", "$staging/Plumbline.app"
            New-Item -ItemType SymbolicLink -Path "$staging/Applications" -Target /Applications | Out-Null
            Invoke-Program hdiutil -Arguments "create", "-quiet", "-volname", "Plumbline $version", "-srcfolder", $staging, "-fs", "HFS+", "-format", "UDZO", $result
            Remove-Item -Recurse -Force $staging
        }
        else {
            Invoke-Program tar -Arguments "-czf", $result, "-C", "dist/desktop", "Plumbline"
        }
    }

    if (-not (Test-Path $result)) { throw "The build did not make $result." }
    Write-Host "Plumbline ${version}: $result" -ForegroundColor Green
}
finally { Pop-Location }
