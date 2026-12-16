# Shared by the scripts in this folder, which load it at their start.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

# Runs a program and stops the script when it fails. With -DryRun it only shows the command.
function Invoke-Program {
    param([string]$Program, [string[]]$Arguments, [switch]$DryRun)
    Write-Host "> $Program $Arguments" -ForegroundColor Cyan
    if ($DryRun) { return }
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE." }
}

# The version in pyproject.toml.
function Get-ProjectVersion {
    $text = [IO.File]::ReadAllText((Join-Path $Root "pyproject.toml"))
    if ($text -notmatch '(?m)^version = "(\d+\.\d+\.\d+)"') {
        throw "There is no version such as 1.2.3 in pyproject.toml."
    }
    $Matches[1]
}

# The installer of the version in pyproject.toml.
function Get-Installer { Join-Path $Root "dist\installer\PlumblineSetup-$(Get-ProjectVersion).exe" }
