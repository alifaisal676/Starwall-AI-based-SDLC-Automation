# Import the workflow files from n8n\workflows\ into the local n8n, publish (activate) the webhook workflows,
# and restart n8n so the webhooks are registered.
# Usage:  .\scripts\deploy-workflows.ps1 [-Ids swM1Analysis001,swReview0000001]   (default: all SW-* files)
# WARNING: importing overwrites the workflow in n8n with the file. Export UI edits first (.\scripts\backup.ps1).

param([string[]] $Ids)
$ErrorActionPreference = 'Continue'   # docker writes progress to stderr; PowerShell 5.1 would treat it as an error
Set-Location (Split-Path $PSScriptRoot -Parent)

$files = Get-ChildItem n8n\workflows -Filter 'sw*.json' | Where-Object { $_.BaseName -ne 'swM0SmokeTest001' }
if ($Ids) { $files = $files | Where-Object { $Ids -contains $_.BaseName } }

foreach ($f in $files) {
    docker compose exec -T n8n n8n import:workflow --input=/backup/workflows/$($f.Name) | Select-String -Pattern 'import' | Out-Host
    $wf = Get-Content $f.FullName -Raw | ConvertFrom-Json
    $hasTrigger = $wf.nodes | Where-Object { $_.type -in 'n8n-nodes-base.webhook', 'n8n-nodes-base.errorTrigger', 'n8n-nodes-base.scheduleTrigger' }
    if ($hasTrigger) {
        docker compose exec -T n8n n8n publish:workflow --id=$($wf.id) | Select-String -Pattern 'ublish' | Out-Host
    }
}
docker compose restart n8n 2>&1 | Out-Null
docker compose up -d --wait n8n 2>&1 | Out-Null
Write-Host "Deployed $($files.Count) workflow(s); n8n restarted."
