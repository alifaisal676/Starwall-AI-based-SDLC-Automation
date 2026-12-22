# GCP setup for the AI SDLC test VM (for Hamza)

**Goal:** create one small VM that runs our n8n pipeline (M1–M4) in Docker, and give Ali access to it.
Ali does everything inside the VM himself (Docker, code, settings).
**Time:** about 15 minutes. **Cost:** about $30/month if the VM runs 24/7 (e2-medium + 30 GB disk + fixed IP).

## What gets created
| # | Item | Name | Why |
|---|---|---|---|
| 1 | Service account | `sdlc-n8n-vm` | the VM's own identity; it can only write backups |
| 2 | Storage bucket | `starwall-sdlc-backups` | daily database backups |
| 3 | Static IP | `sdlc-n8n-ip` | a fixed address, so links in Teams and the Jira rule keep working after restarts |
| 4 | VM | `sdlc-n8n` (e2-medium, Debian 12, 30 GB) | runs n8n + Postgres + Caddy in Docker |
| 5 | Firewall rule | `sdlc-allow-web` | ports 80/443 open (only Caddy listens; it exposes just the review page and the Jira signal) |
| 6 | Firewall rule | `sdlc-allow-iap-ssh` | SSH only through Google's IAP gateway, no direct SSH from the internet |
| 7 | Permissions for Ali | see step 6 | so Ali can log in to the VM and open the n8n editor through a tunnel |

Values used (change them if you prefer): project `starwall-450914`, region `us-central1`, zone `us-central1-a`.
The person running this needs **Owner**, or **Compute Admin + Service Account Admin + Project IAM Admin + Storage Admin**.

---

## Steps (Cloud Shell is easiest: console → the `>_` icon at the top right)

### Step 1 – Settings and APIs
```
PROJECT=starwall-450914; REGION=us-central1; ZONE=us-central1-a
ALI=<Ali's Google account email>   # the email Ali uses to log in to the GCP console
gcloud config set project $PROJECT
gcloud services enable compute.googleapis.com storage.googleapis.com iap.googleapis.com
```

### Step 2 – Service account for the VM + backup bucket
```
gcloud iam service-accounts create sdlc-n8n-vm --display-name="SDLC n8n VM"
SA=sdlc-n8n-vm@$PROJECT.iam.gserviceaccount.com
gcloud storage buckets create gs://starwall-sdlc-backups --location=$REGION --uniform-bucket-level-access
gcloud storage buckets add-iam-policy-binding gs://starwall-sdlc-backups \
  --member=serviceAccount:$SA --role=roles/storage.objectAdmin
```

### Step 3 – Fixed IP address
```
gcloud compute addresses create sdlc-n8n-ip --region=$REGION
IP=$(gcloud compute addresses describe sdlc-n8n-ip --region=$REGION --format='value(address)'); echo $IP
```

### Step 4 – The VM
```
gcloud compute instances create sdlc-n8n --zone=$ZONE --machine-type=e2-medium \
  --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=30GB --boot-disk-type=pd-balanced \
  --address=$IP --service-account=$SA --scopes=cloud-platform --tags=sdlc-n8n \
  --metadata=enable-oslogin=TRUE --labels=owner=ali-faisal
```

### Step 5 – Firewall
```
gcloud compute firewall-rules create sdlc-allow-web --direction=INGRESS --action=allow \
  --rules=tcp:80,tcp:443 --source-ranges=0.0.0.0/0 --target-tags=sdlc-n8n
gcloud compute firewall-rules create sdlc-allow-iap-ssh --direction=INGRESS --action=allow \
  --rules=tcp:22 --source-ranges=35.235.240.0/20 --target-tags=sdlc-n8n
```

### Step 6 – Permissions for Ali
| Role | On | Why Ali needs it |
|---|---|---|
| `roles/iap.tunnelResourceAccessor` | project | connect to the VM through the IAP gateway (SSH + editor tunnel) |
| `roles/compute.osAdminLogin` | project | log in to the VM with his Google account, with sudo (to install Docker) |
| `roles/compute.viewer` | project | see the VM and its IP in the console |
| `roles/iam.serviceAccountUser` | the `sdlc-n8n-vm` service account only | required to log in to a VM that runs as a service account |
| `roles/storage.objectViewer` | the `starwall-sdlc-backups` bucket only | check that backups arrive |
```
for ROLE in roles/iap.tunnelResourceAccessor roles/compute.osAdminLogin roles/compute.viewer; do
  gcloud projects add-iam-policy-binding $PROJECT --member=user:$ALI --role=$ROLE --condition=None
done
gcloud iam service-accounts add-iam-policy-binding $SA --member=user:$ALI --role=roles/iam.serviceAccountUser
gcloud storage buckets add-iam-policy-binding gs://starwall-sdlc-backups --member=user:$ALI --role=roles/storage.objectViewer
```
Ali does **not** need Owner, Editor or any role to create or delete resources.

### Step 7 – Check together
1. Send Ali the IP address (printed in step 3).
2. Ali runs (from Cloud Shell or his laptop with the gcloud CLI):
   ```
   gcloud compute ssh sdlc-n8n --zone=us-central1-a --project=starwall-450914 --tunnel-through-iap
   ```
   He should get a prompt on the VM, and `sudo whoami` should answer `root`. Done.

---

## For Ali (before the session)
- Install the **Google Cloud CLI** on your laptop (https://cloud.google.com/sdk/docs/install), then run
  `gcloud auth login`. You need it on the laptop for the editor tunnel (`-L 5678:localhost:5678`).
  Cloud Shell in the browser also works for plain SSH.
- After Hamza's part, continue with `docs/VM-DEPLOYMENT.md` from **step 2**.
- Nothing secret goes to Hamza: you fill in `.env` on the VM yourself.

## Removing everything later (if needed)
```
gcloud compute instances delete sdlc-n8n --zone=us-central1-a
gcloud compute addresses delete sdlc-n8n-ip --region=us-central1
gcloud compute firewall-rules delete sdlc-allow-web sdlc-allow-iap-ssh
gcloud storage rm -r gs://starwall-sdlc-backups
gcloud iam service-accounts delete sdlc-n8n-vm@starwall-450914.iam.gserviceaccount.com
```
