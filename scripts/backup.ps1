# Backup LearnBridge PostgreSQL database running in Docker Compose.
# Run from the learnbridge folder: powershell -ExecutionPolicy Bypass -File .\scripts\backup.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)   # always work from the project root

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = "backups"
if (-not (Test-Path $backupDir)) {
    New-Item -ItemType Directory -Path $backupDir | Out-Null
}
$backupFile = Join-Path $backupDir "backup_$timestamp.sql"
$containerTmp = "/tmp/backup_$timestamp.sql"

Write-Host "Dumping database inside container to $containerTmp..."
docker compose exec -T db pg_dump -U learnbridge -f $containerTmp learnbridge
if ($LASTEXITCODE -ne 0) {
    Write-Error "pg_dump failed inside container with exit code $LASTEXITCODE"
}

Write-Host "Copying dump file from container to $backupFile..."
docker compose cp "db:$containerTmp" $backupFile
if ($LASTEXITCODE -ne 0) {
    docker compose exec -T db rm -f $containerTmp
    Write-Error "docker compose cp failed with exit code $LASTEXITCODE"
}

# Clean up container temporary file
docker compose exec -T db rm -f $containerTmp

if ((Test-Path $backupFile) -and (Get-Item $backupFile).Length -gt 0) {
    $fileSize = (Get-Item $backupFile).Length
    Write-Host "Backup successful: $backupFile ($fileSize bytes)"
} else {
    Write-Error "Backup file is empty or was not created."
}
