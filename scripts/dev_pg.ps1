param(
    [ValidateSet("start", "stop", "status", "reset")]
    [string]$Action = "start",
    [int]$Port = 55432
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PgBin = "C:\Program Files\PostgreSQL\16\bin"
$DataDir = Join-Path $RepoRoot ".local\pgdata"
$LogFile = Join-Path $RepoRoot ".local\postgres.log"

if (-not (Test-Path (Join-Path $PgBin "pg_ctl.exe"))) {
    throw "PostgreSQL 16 binaries not found at $PgBin"
}

New-Item -ItemType Directory -Force -Path (Join-Path $RepoRoot ".local") | Out-Null

function Initialize-Cluster {
    if (-not (Test-Path (Join-Path $DataDir "PG_VERSION"))) {
        Write-Host "Initializing local PostgreSQL 16 cluster at $DataDir on port $Port..."
        & (Join-Path $PgBin "initdb.exe") -D $DataDir -U sentinel_admin --auth=trust --encoding=UTF8 --locale=C | Out-Host
        Add-Content -Path (Join-Path $DataDir "postgresql.conf") -Value "`nport = $Port`nlisten_addresses = '127.0.0.1'`nmax_connections = 100"
    }
}

if ($Action -eq "reset") {
    if (Test-Path (Join-Path $DataDir "postmaster.pid")) {
        & (Join-Path $PgBin "pg_ctl.exe") -D $DataDir stop -m fast | Out-Host
    }
    if (Test-Path $DataDir) {
        Remove-Item -Recurse -Force $DataDir
    }
    $Action = "start"
}

if ($Action -eq "start") {
    Initialize-Cluster
    if (-not (Test-Path (Join-Path $DataDir "postmaster.pid"))) {
        Start-Process -FilePath (Join-Path $PgBin "pg_ctl.exe") -ArgumentList @("-D", $DataDir, "-l", $LogFile, "start") -NoNewWindow -Wait
    }
    & (Join-Path $PgBin "pg_isready.exe") -h 127.0.0.1 -p $Port | Out-Host

    $DbExists = & (Join-Path $PgBin "psql.exe") -h 127.0.0.1 -p $Port -U sentinel_admin -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='sentinel'"
    if ($DbExists -ne "1") {
        & (Join-Path $PgBin "createdb.exe") -h 127.0.0.1 -p $Port -U sentinel_admin sentinel | Out-Host
    }

    $RoleSql = @"
DO `$`$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sentinel_app') THEN
        CREATE ROLE sentinel_app LOGIN PASSWORD 'local_dev_app_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    ELSE
        ALTER ROLE sentinel_app WITH PASSWORD 'local_dev_app_pw';
    END IF;
    ALTER ROLE sentinel_admin WITH PASSWORD 'local_dev_admin_pw';
END
`$`$;
GRANT CONNECT ON DATABASE sentinel TO sentinel_app;
GRANT USAGE ON SCHEMA public TO sentinel_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO sentinel_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO sentinel_app;
"@
    $RoleSql | & (Join-Path $PgBin "psql.exe") -h 127.0.0.1 -p $Port -U sentinel_admin -d sentinel -v ON_ERROR_STOP=1 | Out-Host
    Write-Host "Local PostgreSQL ready on 127.0.0.1:$Port (database=sentinel, admin=sentinel_admin, app=sentinel_app)"
} elseif ($Action -eq "stop") {
    if (Test-Path (Join-Path $DataDir "postmaster.pid")) {
        & (Join-Path $PgBin "pg_ctl.exe") -D $DataDir stop -m fast | Out-Host
    }
} elseif ($Action -eq "status") {
    & (Join-Path $PgBin "pg_isready.exe") -h 127.0.0.1 -p $Port | Out-Host
}
