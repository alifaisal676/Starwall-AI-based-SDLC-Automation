# Restore one database from a backup folder made by backup.ps1.
# Usage:  .\scripts\restore.ps1 -Backup 20261218-160000 -Database sdlc [-Target sdlc_restore_test]
#   -Target defaults to the same name as -Database. Restoring over a live database replaces its contents:
#   stop n8n first (docker compose stop n8n) when restoring "n8n" or "sdlc".

param(
    [Parameter(Mandatory)] [string] $Backup,
    [Parameter(Mandatory)] [ValidateSet('n8n', 'sdlc')] [string] $Database,
    [string] $Target = $Database
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path "backups/$Backup/$Database.dump")) { throw "backups/$Backup/$Database.dump not found" }

docker compose exec -T postgres sh -c "dropdb -U `"`$POSTGRES_USER`" --if-exists $Target && createdb -U `"`$POSTGRES_USER`" $Target && pg_restore -U `"`$POSTGRES_USER`" -d $Target --no-owner /backups/$Backup/$Database.dump"
if ($LASTEXITCODE -ne 0) { throw "restore failed" }
Write-Host "Restored $Database from $Backup into database '$Target'."
