"""docker compose for m5/, with WORKER_URL / WORKER_KEY loaded from the main .env (values are never printed).
Usage: python m5/dc.py <compose args>   e.g.  python m5/dc.py up -d adapter"""
import os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "eval"))
from run_eval import load_env  # noqa: E402
e = load_env()
env = {**os.environ, "WORKER_URL": e["CLOUDFLARE_WORKER_URL"], "WORKER_KEY": e["CLOUDFLARE_WORKER_KEY"], "MSYS_NO_PATHCONV": "1"}
sys.exit(subprocess.call(["docker", "compose", *sys.argv[1:]], cwd=Path(__file__).parent, env=env))
