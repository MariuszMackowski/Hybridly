# Hybridly installer / updater for Windows (Docker Desktop).
#   irm https://raw.githubusercontent.com/MariuszMackowski/Hybridly/main/install.ps1 | iex
# Re-run it any time to update. Env overrides: HYBRIDLY_DIR, WEB_PORT, TIMEZONE.
# Works in Windows PowerShell 5.1 and PowerShell 7+.

$RepoUrl = 'https://github.com/MariuszMackowski/Hybridly.git'
$Dir = if ($env:HYBRIDLY_DIR) { $env:HYBRIDLY_DIR } else { Join-Path $HOME 'hybridly' }

function Say($msg) { Write-Host '==> ' -ForegroundColor Yellow -NoNewline; Write-Host $msg }
# Throw instead of exit: with `irm | iex` an exit would close the user's PowerShell window.
function Die($msg) { throw $msg }

function Ask($prompt, $default) {
    $answer = Read-Host "$prompt [$default]"
    if ([string]::IsNullOrWhiteSpace($answer)) { $default } else { $answer.Trim() }
}

function Require {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Die 'git is not installed: https://git-scm.com/download/win' }
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Die 'Docker Desktop is not installed: https://docs.docker.com/desktop/setup/install/windows-install/' }
    docker compose version *> $null
    if ($LASTEXITCODE -ne 0) { Die 'Docker Compose v2 is missing (docker compose ...).' }
    docker info *> $null
    if ($LASTEXITCODE -ne 0) { Die 'Cannot talk to Docker. Is Docker Desktop running?' }
}

function Fetch-Code {
    $here = Get-Location
    if ((Test-Path 'docker-compose.yml') -and (Test-Path '.git') -and
        (Select-String -Path 'docker-compose.yml' -Pattern '^name: hybridly' -Quiet)) {
        $script:Dir = $here.Path
    }
    if (Test-Path (Join-Path $Dir '.git')) {
        Say "Updating $Dir"
        git -C $Dir pull --ff-only
    } else {
        Say "Cloning into $Dir"
        # Keep LF line endings: the shell scripts run inside Linux containers and break with CRLF.
        git clone --depth 1 -c core.autocrlf=false $RepoUrl $Dir
    }
    if ($LASTEXITCODE -ne 0) { Die 'git failed.' }
    Set-Location $Dir
}

function Detect-Timezone {
    # .NET 6+ (PowerShell 7) can map the Windows zone to an IANA name; 5.1 cannot.
    $iana = $null
    try {
        if ([System.TimeZoneInfo]::TryConvertWindowsIdToIanaId((Get-TimeZone).Id, [ref]$iana)) { return $iana }
    } catch { }
    'Europe/Warsaw'
}

function New-Password {
    $chars = [char[]]'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    $bytes = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    -join ($bytes | ForEach-Object { $chars[$_ % $chars.Length] })
}

function Write-Env {
    if (Test-Path '.env') { Say 'Keeping existing .env'; return }
    $port = if ($env:WEB_PORT) { $env:WEB_PORT } else { Ask 'Web port' '8080' }
    $tz = if ($env:TIMEZONE) { $env:TIMEZONE } else { Ask 'Timezone (IANA name)' (Detect-Timezone) }
    $content = @(
        'POSTGRES_USER=hybridly'
        "POSTGRES_PASSWORD=$(New-Password)"
        'POSTGRES_DB=hybridly'
        "WEB_PORT=$port"
        "TIMEZONE=$tz"
        ''
        '# HTTPS URL of this machine (e.g. Tailscale) - enables the direct COROS login redirect'
        'PUBLIC_URL='
        ''
    ) -join "`n"
    # UTF-8 without BOM and LF endings, so docker compose reads the first key correctly.
    [System.IO.File]::WriteAllText((Join-Path (Get-Location) '.env'), $content, (New-Object System.Text.UTF8Encoding $false))
    Say 'Created .env (random database password)'
}

# The backend migrates the database before serving, so a healthy API means the tables exist.
function Wait-ForBackend {
    $probe = "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"
    for ($i = 0; $i -lt 60; $i++) {
        docker compose exec -T backend python -c $probe *> $null
        if ($LASTEXITCODE -eq 0) { return }
        Start-Sleep -Seconds 2
    }
    Die 'Backend did not come up; check: docker compose logs backend'
}

function Start-Stack {
    New-Item -ItemType Directory -Force -Path 'data\fit' | Out-Null
    Say 'Building and starting containers (first build takes a few minutes)'
    docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { Die 'docker compose up failed.' }
    Wait-ForBackend
    Say 'Adding the starter exercise catalog'
    docker compose exec -T backend python -m app.cli seed-exercises *> $null
    if ($LASTEXITCODE -ne 0) { Die 'Seeding the exercise catalog failed.' }
}

function Main {
    # Windows PowerShell 5.1 turns native stderr into errors under 'Stop'; exit codes are checked instead.
    $ErrorActionPreference = 'Continue'
    Require
    Fetch-Code
    Write-Env
    Start-Stack
    $port = (Select-String -Path '.env' -Pattern '^WEB_PORT=(.*)$').Matches.Groups[1].Value
    if (-not $port) { $port = '8080' }
    Say "Done. Open http://localhost:$port (or this machine's address on your network)."
    Say 'Autostart: enable "Start Docker Desktop when you sign in" in Docker Desktop settings; the containers restart with it.'
}

Push-Location
try { Main }
catch { Write-Host 'Error: ' -ForegroundColor Red -NoNewline; Write-Host $_.Exception.Message }
finally { Pop-Location }
