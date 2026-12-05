param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
Write-Host "=== SENTINEL One-Command E2E Verification & Demo ==="

# 1. Start local PostgreSQL 16 daemon if not already accepting connections
$PgBin = "C:\Program Files\PostgreSQL\16\bin"
$DataDir = Join-Path $RepoRoot ".local\pgdata"
& (Join-Path $PgBin "pg_isready.exe") -h 127.0.0.1 -p 55432 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $DataDir "postmaster.pid")
    Start-Process -FilePath (Join-Path $PgBin "postgres.exe") -ArgumentList @("-D", $DataDir) -WindowStyle Hidden
    Start-Sleep -Seconds 2
}

# 2. Apply migrations & idempotent demo bootstrap
& .venv\Scripts\alembic.exe upgrade head
& .venv\Scripts\sentinel.exe bootstrap-demo

# 3. Ensure synthetic 4-way corpus & sample calls exist
& .venv\Scripts\python.exe -c "from pathlib import Path; from sentinel.datasets.generator import materialize_corpus_files; print(materialize_corpus_files(Path('data')))"

# 4. Run full end-to-end sample evaluation batch
& .venv\Scripts\sentinel.exe eval-batch data/samples/demo_calls.json

# 5. Execute core invariant & security pytest gates
& .venv\Scripts\pytest.exe tests/invariants tests/security

$Stopwatch.Stop()
$ElapsedSec = [math]::Round($Stopwatch.Elapsed.TotalSeconds, 2)
Write-Host "=== SENTINEL E2E completed cleanly in $ElapsedSec seconds (ceiling: 180s) ==="
if ($ElapsedSec -gt 180) {
    throw "Exceeded 180-second execution ceiling ($ElapsedSec s)"
}
