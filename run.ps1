<#
.SYNOPSIS
  Set up SkyConnect (first run only) and start it. Windows.

.EXAMPLE
  .\run.ps1            # start; creates the database on the first run
  .\run.ps1 -Reset     # wipe and reseed the database first (use before a demo)
  .\run.ps1 -Port 5050 # use a different port
  .\run.ps1 -DevLogin  # enable the development-only "sign in as any role" shortcut at /dev/login

If PowerShell blocks the script, run:
  powershell -ExecutionPolicy Bypass -File .\run.ps1
#>
param(
    [switch]$Reset,
    [switch]$DevLogin,
    [int]$Port = 5000
)
$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$versionCheck = 'import sys; sys.exit(0 if sys.version_info[:2] >= (3, 12) else 1)'

# 1. Virtual environment (first run only)
if (-not (Test-Path $venvPython)) {
    $base = $null
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -c $versionCheck 2>$null
        if ($LASTEXITCODE -eq 0) { $base = @('py', '-3.12') }
    }
    if (-not $base -and (Get-Command python -ErrorAction SilentlyContinue)) {
        & python -c $versionCheck 2>$null
        if ($LASTEXITCODE -eq 0) { $base = @('python') }
    }
    if (-not $base) {
        throw 'Python 3.12 or newer was not found. Install Python 3.12 from https://www.python.org/downloads/ and run this script again.'
    }
    Write-Host 'Creating the virtual environment in .venv ...'
    $exe = $base[0]
    $baseArgs = @()
    if ($base.Count -gt 1) { $baseArgs = $base[1..($base.Count - 1)] }
    & $exe @baseArgs -m venv .venv
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPython)) { throw 'Could not create the virtual environment.' }
}

# 2. Dependencies (only when requirements.txt has changed)
$hashFile = Join-Path $PSScriptRoot '.venv\requirements.sha256'
$newHash = (Get-FileHash -Path 'requirements.txt' -Algorithm SHA256).Hash.ToLower()
$oldHash = ''
if (Test-Path $hashFile) { $oldHash = (Get-Content -Path $hashFile -Raw).Trim() }
if ($newHash -ne $oldHash) {
    Write-Host 'Installing dependencies ...'
    & $venvPython -m pip install --quiet --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Installing dependencies failed. See the messages above.' }
    Set-Content -Path $hashFile -Value $newHash -Encoding ascii
}

# 3. Database: -Reset always reseeds. Otherwise reseed unless a demo is in progress
#    (flights still listed and something already done). Seeding puts SC101 1-2 h from now.
if ($Reset) {
    & $venvPython -m flask --app app reset-db
    if ($LASTEXITCODE -ne 0) { throw 'Resetting the database failed. See the messages above.' }
}
else {
    & $venvPython -m flask --app app ensure-demo-data
    if ($LASTEXITCODE -ne 0) { throw 'Checking the demo data failed. See the messages above.' }
}

# 4. Start
Write-Host "Starting SkyConnect at http://127.0.0.1:$Port  (press Ctrl+C to stop)"
if ($DevLogin) {
    Write-Host "Dev sign-in is ON: open http://127.0.0.1:$Port/dev/login to sign in as any role."
}
# The variable is set only while the app runs, so it never lingers in your PowerShell session.
$previousDevLogin = $env:SKYCONNECT_DEV_LOGIN
if ($DevLogin) { $env:SKYCONNECT_DEV_LOGIN = '1' } else { $env:SKYCONNECT_DEV_LOGIN = $null }
try {
    & $venvPython -m flask --app app run --port $Port
}
finally {
    $env:SKYCONNECT_DEV_LOGIN = $previousDevLogin
}
