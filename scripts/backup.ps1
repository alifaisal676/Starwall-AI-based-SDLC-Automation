# Back up everything needed to rebuild this machine's n8n setup.
#   1. pg_dump of both databases (n8n + sdlc)  -> backups\<timestamp>\*.dump
#   2. every n8n workflow as JSON              -> n8n\workflows\  (commit these to git)
# Usage:  .\scripts\backup.ps1
# The dumps hold encrypted n8n credentials and story data: keep backups\ out of git (it is gitignored)
# and copy them somewhere safe off this laptop. Restoring credentials also needs N8N_ENCRYPTION_KEY from .env.

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$dir = "backups/$stamp"
New-Item -ItemType Directory -Force $dir | Out-Null

foreach ($db in 'n8n', 'sdlc') {
    docker compose exec -T postgres sh -c "pg_dump -U `"`$POSTGRES_USER`" -d $db -Fc -f /backups/$stamp/$db.dump"
    if ($LASTEXITCODE -ne 0) { throw "pg_dump of $db failed" }
}

docker compose exec -T n8n n8n export:workflow --all --separate --pretty --output=/backup/workflows/
if ($LASTEXITCODE -ne 0) { throw "workflow export failed" }

Get-ChildItem $dir | Select-Object Name, Length | Format-Table -AutoSize
Write-Host "Backup done: $dir  (workflows exported to n8n\workflows\ - commit them)"
