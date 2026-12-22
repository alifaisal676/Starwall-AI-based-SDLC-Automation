# Deploy M1–M4 to a GCP VM (test deployment)

The same Docker setup as on the laptop, on a small Google Cloud VM, so developers can approve from anywhere.
About 1 hour, done by Ali and Hamza together. Everything stays in **dry_run** (nothing written to Jira) until step 9.

```
 Internet ──► Caddy (doorman, ports 80/443) ──► only 3 addresses: review page, decision form, Jira signal
                                                  everything else: "Not found"
 VM:  Caddy + n8n + Postgres (Docker)            n8n editor: only through an SSH tunnel (admins)
```

**Words used:**
- **Caddy**: a small web server in front of n8n. It's the only thing open to the internet and lets through just
  the 3 addresses people and Jira need. It also gets a free HTTPS certificate automatically.
- **sslip.io**: a free service that turns an IP address into a web address: `34-123-45-67.sslip.io` points to
  `34.123.45.67`. That's enough for HTTPS without buying a domain.
- **Static IP**: a fixed address for the VM. Without it, the address changes when the VM restarts, and every
  link and the Jira rule would break.
- **SSH tunnel**: a private connection from your laptop to the VM. The n8n editor is only reachable this way.
- **Deploy key**: a read-only key that lets only this VM download only our GitHub repo.

Values used below (change if Hamza prefers others): project `starwall-450914`, region `us-central1`, zone
`us-central1-a`, VM `sdlc-n8n`.

---

## 1. Create the VM (Hamza, in Cloud Shell or a terminal with gcloud)
```
PROJECT=starwall-450914; REGION=us-central1; ZONE=us-central1-a
gcloud config set project $PROJECT
gcloud services enable compute.googleapis.com storage.googleapis.com iap.googleapis.com

# a robot user for the VM, allowed only to write backups
gcloud iam service-accounts create sdlc-n8n-vm --display-name="SDLC n8n VM"
SA=sdlc-n8n-vm@$PROJECT.iam.gserviceaccount.com
gcloud storage buckets create gs://starwall-sdlc-backups --location=$REGION --uniform-bucket-level-access
gcloud storage buckets add-iam-policy-binding gs://starwall-sdlc-backups --member=serviceAccount:$SA --role=roles/storage.objectAdmin

# fixed address + the VM
gcloud compute addresses create sdlc-n8n-ip --region=$REGION
IP=$(gcloud compute addresses describe sdlc-n8n-ip --region=$REGION --format='value(address)'); echo $IP
gcloud compute instances create sdlc-n8n --zone=$ZONE --machine-type=e2-medium \
  --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=30GB --boot-disk-type=pd-balanced \
  --address=$IP --service-account=$SA --scopes=cloud-platform --tags=sdlc-n8n --labels=owner=ali-faisal

# open only web (80/443) to everyone, and SSH only through Google's IAP gate
gcloud compute firewall-rules create sdlc-allow-web --direction=INGRESS --action=allow --rules=tcp:80,tcp:443 \
  --source-ranges=0.0.0.0/0 --target-tags=sdlc-n8n
gcloud compute firewall-rules create sdlc-allow-iap-ssh --direction=INGRESS --action=allow --rules=tcp:22 \
  --source-ranges=35.235.240.0/20 --target-tags=sdlc-n8n
```
Write down the IP. Your web address is the IP with dashes: e.g. `34.123.45.67` → `34-123-45-67.sslip.io`.

## 2. Log in to the VM and install Docker
```
gcloud compute ssh sdlc-n8n --zone=us-central1-a --tunnel-through-iap
# now on the VM:
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
sudo apt-get install -y git python3
exit      # log out and in again so the docker group applies
```

## 3. Download the code (deploy key)
```
gcloud compute ssh sdlc-n8n --zone=us-central1-a --tunnel-through-iap
ssh-keygen -t ed25519 -N "" -f ~/.ssh/github_deploy && cat ~/.ssh/github_deploy.pub
```
Copy the printed line. On GitHub: repo → **Settings → Deploy keys → Add deploy key**, paste it, leave
"Allow write access" **off**. Then on the VM:
```
cat >> ~/.ssh/config <<'X'
Host github.com
  IdentityFile ~/.ssh/github_deploy
X
git clone git@github.com:alifaisal676/Starwall-AI-based-SDLC-Automation.git sdlc
cd sdlc
```

## 4. Create `.env`
```
cp .env.example .env
nano .env
```
Fill it in exactly like the laptop's `.env` (same gateway key, Lambda URLs, Jira, Figma, Teams webhook,
JIRA_EVENT_SECRET; new random POSTGRES_PASSWORD and N8N_ENCRYPTION_KEY are fine), plus these VM lines:
```
COMPOSE_FILE=docker-compose.yml:docker-compose.vm.yml
PUBLIC_HOST=34-123-45-67.sslip.io
N8N_PUBLIC_URL=https://34-123-45-67.sslip.io
TZ=Asia/Karachi
```
(Use your IP. `nano`: Ctrl+O saves, Ctrl+X exits.)

## 5. Start everything
```
docker compose up -d
docker compose ps        # postgres, n8n and caddy should be "Up" (healthy)
```
Check from your laptop's browser:
- `https://34-123-45-67.sslip.io/` → **Not found** (good: everything closed)
- `https://34-123-45-67.sslip.io/webhook/sw-review?token=x` → a page saying **Invalid link** (good: the review page works)

## 6. n8n account, credentials, workflows
Open the editor through the SSH tunnel. On your laptop:
```
gcloud compute ssh sdlc-n8n --zone=us-central1-a --tunnel-through-iap -- -L 5678:localhost:5678
```
Keep that window open, then browse to http://localhost:5678 and create the n8n owner account. Then on the VM:
```
python3 scripts/setup-credentials.py
chmod +x scripts/deploy-workflows.sh deploy/backup.sh
./scripts/deploy-workflows.sh
```

## 7. Settings
```
docker compose exec -T postgres psql -U sdlc_admin -d sdlc -c "
update sdlc.settings set value='y6PAJQbdx0pwDtiI1RGvGU' where key='figma_file_key';
update sdlc.settings set value='ai-analyze' where key='trigger_label';
update sdlc.settings set value='true' where key='teams_notify';
update sdlc.settings set value='true' where key='auto_start';"
```
- `trigger_label`: the Jira label that starts a story (`ai-analyze` for testing; later the sprint label, e.g. `January`).
- `auto_start=true`: labelled stories start by themselves. `jira_write_mode` / `specs_write_mode` stay `dry_run`.

## 8. Jira rule (someone with Jira admin rights, ~5 min)
Jira → project SW → **Project settings → Automation → Create rule**:
1. **Trigger:** "Field value changed" → field **Labels**. (Add a second trigger "Issue created" if offered.)
2. **Condition:** "Issue fields condition" → **Issue Type** equals **Story**.
3. **Condition:** "Issue fields condition" → **Labels** contains **ai-analyze** (the trigger_label).
4. **Action:** "Send web request":
   - URL: `https://34-123-45-67.sslip.io/webhook/sw-jira-event`
   - Method: **POST**, Web request body: **Custom data**: `{"key": "{{issue.key}}"}`
   - Header: `X-Webhook-Secret` = the JIRA_EVENT_SECRET from `.env`
5. Name it "AI SDLC: start story" and turn it on.

If the VM was off when a story got its label, the 30-minute catch-up starts it anyway (max 3 at a time).

## 9. Test
1. **Automatic test** (on the VM, ~20 min, uses a story never processed, e.g. SW-4227):
   `python3 tools/gate_test.py SW-4227`. It checks the Jira signal, revise/approve at each step, no duplicates
   on retry, and reject. All checks must pass.
2. **Real people:** add the label `ai-analyze` to one test story in Jira. Within a minute a Teams message arrives.
   A developer opens the link, presses **Revise** with a note → a new version arrives → **Approve** → design →
   tasks. Check the results with Ahmad.
3. **Go live** (only after the team agrees): set `jira_write_mode` and `specs_write_mode` to `live` for one story's run.

## 10. Backups (every weekday 19:00)
```
crontab -e
# add this line (one line):
0 19 * * 1-5 cd ~/sdlc && ./deploy/backup.sh gs://starwall-sdlc-backups >> ~/backup.log 2>&1
```
Test it once by hand: `./deploy/backup.sh gs://starwall-sdlc-backups`.

## Updating later
```
cd ~/sdlc && git pull
./scripts/deploy-workflows.sh            # when workflows changed (not during a run: it restarts n8n)
# new database file db/schema/00N_*.sql:
docker compose exec -T postgres psql -U sdlc_admin -d sdlc -v ON_ERROR_STOP=1 -f /schema/00N_name.sql
```

## Good to know
- **Cost**: e2-medium + disk + fixed IP ≈ $30/month if on 24/7. To save money later, a schedule can switch it
  off at night (the catch-up starts missed stories in the morning).
- **Review links** are protected by an unguessable token in each link; the Jira signal by the secret header.
  Only people who get the Teams message can open a review. For production we can add a company login later.
- **Who approved**: the review page asks for the name; it is recorded with every decision.
