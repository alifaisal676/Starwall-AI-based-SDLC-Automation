"""Create the 5 n8n credentials the workflows use, from the values in .env.

Run once after `docker compose up -d` and after creating the n8n owner account in the browser:
    python scripts/setup-credentials.py

Safe to run again: it overwrites the same 5 credentials (fixed ids) with the current .env values.
The secrets only pass through a temporary file inside the n8n container, which is deleted afterwards.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_env() -> dict:
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = re.split(r"\s+#", v, maxsplit=1)[0].strip().strip("\"'")
    return env


def main() -> None:
    env = read_env()
    need = ["POSTGRES_USER", "POSTGRES_PASSWORD", "GATEWAY_API_KEY", "JIRA_EMAIL", "JIRA_API_TOKEN", "FIGMA_TOKEN",
            "JIRA_EVENT_SECRET"]
    missing = [k for k in need if not env.get(k)]
    if missing:
        sys.exit(f"Fill these in .env first: {', '.join(missing)}")

    creds = [
        {"id": "swPgSdlc0000001", "name": "Postgres sdlc (local)", "type": "postgres",
         "data": {"host": "postgres", "port": 5432, "database": "sdlc", "user": env["POSTGRES_USER"],
                  "password": env["POSTGRES_PASSWORD"], "ssl": "disable"}},
        {"id": "swGatewayKey001", "name": "Gateway API key", "type": "httpHeaderAuth",
         "data": {"name": "X-Api-Key", "value": env["GATEWAY_API_KEY"]}},
        {"id": "swJiraAli000001", "name": "Jira (Ali)", "type": "httpBasicAuth",
         "data": {"user": env["JIRA_EMAIL"], "password": env["JIRA_API_TOKEN"]}},
        {"id": "swFigmaToken001", "name": "Figma token", "type": "httpHeaderAuth",
         "data": {"name": "X-Figma-Token", "value": env["FIGMA_TOKEN"]}},
        # checked by the Jira signal webhook (sw-jira-event); the Jira Automation rule sends the same header
        {"id": "swJiraEventKey1", "name": "Jira event secret", "type": "httpHeaderAuth",
         "data": {"name": "X-Webhook-Secret", "value": env["JIRA_EVENT_SECRET"]}},
    ]

    container = subprocess.run(["docker", "compose", "ps", "-q", "n8n"], cwd=ROOT, capture_output=True,
                               text=True, check=True).stdout.strip()
    if not container:
        sys.exit("n8n is not running: start it with `docker compose up -d`")
    try:
        # Write the file as n8n's own user via stdin. (docker cp keeps the host user's uid on Linux, and n8n
        # then cannot read the file.) Nothing is written to the host disk.
        subprocess.run(["docker", "compose", "exec", "-T", "n8n", "sh", "-c", "umask 077; cat > /tmp/sw-creds.json"],
                       cwd=ROOT, input=json.dumps(creds), text=True, check=True)
        out = subprocess.run(["docker", "compose", "exec", "-T", "n8n", "n8n", "import:credentials",
                              "--input=/tmp/sw-creds.json"], cwd=ROOT, capture_output=True, text=True)
        print((out.stdout + out.stderr).strip().splitlines()[-1] if (out.stdout + out.stderr).strip() else "")
        if out.returncode != 0:
            sys.exit("Import failed. Did you create the n8n owner account at http://localhost:5678 first?")
    finally:
        subprocess.run(["docker", "compose", "exec", "-T", "-u", "root", "n8n", "rm", "-f", "/tmp/sw-creds.json"],
                       cwd=ROOT, capture_output=True)
    print("Created/updated: " + ", ".join(c["name"] for c in creds))


if __name__ == "__main__":
    main()
