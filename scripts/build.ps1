<#
.SYNOPSIS
Runs the tests and builds the Windows installer.
.DESCRIPTION
The result is dist\installer\PlumblineSetup-X.Y.Z.exe. Needs uv and Inno Setup.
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
    if (-not $SkipTests) { Invoke-Program uv run, pytest, -q }
    Invoke-Program uv run, patera, cli, installer:build
    Write-Host "Plumbline $(Get-ProjectVersion): $(Get-Installer)" -ForegroundColor Green
}
finally { Pop-Location }
