#!/usr/bin/env bash
# Linux/VM version of deploy-workflows.ps1: import the workflow files into n8n, publish the ones with a
# trigger, restart n8n so the webhooks are registered.  Usage: ./scripts/deploy-workflows.sh
# WARNING: importing overwrites the workflows in n8n with the files. Don't run it while a story is running.
set -euo pipefail
cd "$(dirname "$0")/.."
# On the VM, .env contains COMPOSE_FILE=docker-compose.yml:docker-compose.vm.yml, so plain "docker compose" uses both files.
COMPOSE=(docker compose)
n=0
for f in n8n/workflows/sw*.json; do
  name=$(basename "$f")
  [ "$name" = "swM0SmokeTest001.json" ] && continue
  "${COMPOSE[@]}" exec -T n8n n8n import:workflow --input="/backup/workflows/$name" | grep -i import || true
  if grep -q -e '"n8n-nodes-base.webhook"' -e '"n8n-nodes-base.errorTrigger"' -e '"n8n-nodes-base.scheduleTrigger"' "$f"; then
    id=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['id'])" "$f")
    "${COMPOSE[@]}" exec -T n8n n8n publish:workflow --id="$id" | grep -i ublish || true
  fi
  n=$((n + 1))
done
"${COMPOSE[@]}" restart n8n >/dev/null
"${COMPOSE[@]}" up -d --wait n8n >/dev/null
echo "Deployed $n workflow(s); n8n restarted."
