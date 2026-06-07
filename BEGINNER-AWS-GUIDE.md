# AWS Deployment — Complete Beginner Guide

You do **not** need prior AWS or Docker experience. Follow these steps in order.  
Total time: **2–4 hours** the first time (mostly waiting for builds).

---

## What you are building

```text
Your browser
    → AWS Amplify (website — React app)
    → AWS backend server (Docker container with FFmpeg + WhisperX + Flask)
    → Google Gemini API (translation)
```

**Why Docker?** It packages your backend so AWS can run it the same way on any server.

**Why not one AWS service for everything?** Video + AI processing is too heavy for simple “serverless” (Lambda). You need a real server (ECS Fargate).

---

# PHASE 0 — Install tools (30 minutes)

## Step 0.1 — Create an AWS account

1. Go to [https://aws.amazon.com](https://aws.amazon.com)
2. Click **Create an AWS Account**
3. Enter email, password, payment method (required — free tier may apply but Fargate usually costs money)
4. Choose **Basic support (free)**
5. Sign in to the **AWS Console**: [https://console.aws.amazon.com](https://console.aws.amazon.com)

**Pick a region** (top-right dropdown). Use one close to you, e.g.:

- India → **Asia Pacific (Mumbai) `ap-south-1`**
- US → **US East (N. Virginia) `us-east-1`**

Keep the same region for **all** steps below.

---

## Step 0.2 — Install Docker Desktop

1. Download: [https://www.docker.com/products/docker-desktop/](https://www.docker.com/products/docker-desktop/)
2. Install and **restart** your PC if asked
3. Open **Docker Desktop** and wait until it says **Engine running**
4. Test in PowerShell:

```powershell
docker --version
```

You should see something like `Docker version 24.x`.

---

## Step 0.3 — Install AWS CLI

1. Download: [https://aws.amazon.com/cli/](https://aws.amazon.com/cli/) → Windows MSI installer
2. Install, then **close and reopen** PowerShell
3. Test:

```powershell
aws --version
```

---

## Step 0.4 — Create an AWS access key (for CLI)

1. AWS Console → search **IAM**
2. Left menu → **Users** → **Create user**
3. User name: `subtitle-deploy`
4. Click **Next** → attach policy **AdministratorAccess** (for learning/demo only; restrict later for production)
5. Create user → open the user → **Security credentials** tab
6. **Create access key** → choose **Command Line Interface (CLI)** → Create
7. Copy **Access key ID** and **Secret access key** (save them — secret shown once)

Configure CLI in PowerShell:

```powershell
aws configure
```

Enter when prompted:

- AWS Access Key ID: `paste yours`
- AWS Secret Access Key: `paste yours`
- Default region: `ap-south-1` (or your region)
- Default output format: `json`

Test:

```powershell
aws sts get-caller-identity
```

You should see your account ID in JSON.

---

## Step 0.5 — Push code to GitHub (for Amplify frontend)

1. Create a repo on [https://github.com/new](https://github.com/new) (private is fine)
2. In PowerShell:

```powershell
cd C:\Users\Varshini\Projects\media-subtitle-localization
git add -A
git commit -m "Prepare for AWS deployment"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/media-subtitle-localization.git
git push -u origin main
```

Replace `YOUR_GITHUB_USERNAME`. Use GitHub login if prompted.

> **Important:** `backend/.env` is gitignored — your Gemini key is **not** pushed to GitHub.

---

# PHASE 1 — Backend: Docker image → AWS (60–90 minutes)

## Step 1.1 — What is ECR?

**Amazon ECR** = Docker image storage in AWS.  
You build the image on your PC, upload it, then AWS runs it.

---

## Step 1.2 — Create ECR repository (Console)

1. AWS Console → search **ECR**
2. Click **Create repository**
3. Name: `subtitle-localization-api`
4. Leave other defaults → **Create repository**
5. Open the repository → copy the **URI** (looks like `123456789012.dkr.ecr.ap-south-1.amazonaws.com/subtitle-localization-api`)

---

## Step 1.3 — Build and push Docker image (PowerShell)

Copy this block. **Edit only the first two lines** if your region or repo name differs.

```powershell
$REGION = "ap-south-1"
$REPO = "subtitle-localization-api"
$ACCOUNT = (aws sts get-caller-identity --query Account --output text)
$URI = "$ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO"

# Log in Docker to AWS
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin "$ACCOUNT.dkr.ecr.$REGION.amazonaws.com"

# Build (15–30 min first time — be patient)
cd C:\Users\Varshini\Projects\media-subtitle-localization\backend
docker build -t $REPO .

# Tag and push
docker tag "${REPO}:latest" "${URI}:latest"
docker push "${URI}:latest"
```

When done, in ECR you should see image tag **latest** with a recent push time.

**If build fails:** ensure Docker Desktop is running and you have ~10 GB free disk space.

---

## Step 1.4 — Store Gemini API key in AWS

1. Console → search **Secrets Manager**
2. **Store a new secret**
3. Type: **Other type of secret**
4. Key/value: `GEMINI_API_KEY` = `your_actual_gemini_key`
5. Secret name: `subtitle/gemini-api-key`
6. **Store** → copy the **Secret ARN** (long string starting with `arn:aws:secretsmanager:`)

---

## Step 1.5 — Create ECS cluster

1. Console → search **ECS**
2. **Clusters** → **Create cluster**
3. Name: `subtitle-cluster`
4. Infrastructure: **AWS Fargate (serverless)**
5. **Create**

---

## Step 1.6 — Create task definition

1. ECS → **Task definitions** → **Create new task definition** → **Create new task definition with JSON**
2. Delete the sample JSON and paste contents from this file in your project:

   `aws/ecs-task-definition.json`

3. **Replace these placeholders** in the JSON:

   | Placeholder | Replace with |
   |-------------|--------------|
   | `ACCOUNT_ID` | Your 12-digit account ID |
   | `REGION` | e.g. `ap-south-1` |
   | `SECRET_ARN` | Full ARN from Secrets Manager |

4. **Create**

> Task uses **4 vCPU + 8 GB RAM** — needed for WhisperX. Do not reduce for demo.

---

## Step 1.7 — Create Application Load Balancer (ALB)

1. Console → **EC2** → **Load Balancers** → **Create load balancer**
2. Choose **Application Load Balancer**
3. Name: `subtitle-alb`
4. Scheme: **Internet-facing**
5. IP address type: **IPv4**
6. Network mapping: select **default VPC**, check **at least 2 Availability Zones** (two subnets)
7. Security group: create new → allow **HTTP port 80** from anywhere (`0.0.0.0/0`)
8. Listeners: HTTP :80
9. **Target group** (create new):
   - Target type: **IP addresses**
   - Name: `subtitle-tg`
   - Protocol: HTTP, Port: **5000**
   - Health check path: **`/api/health`**
10. Create load balancer

After creation, copy **DNS name** (e.g. `subtitle-alb-1234567890.ap-south-1.elb.amazonaws.com`).

**Increase timeout (important for video uploads):**

1. Select the load balancer → **Attributes** → **Edit**
2. **Idle timeout** → **600** seconds → Save

---

## Step 1.8 — Run ECS service (backend live)

1. ECS → **Clusters** → `subtitle-cluster` → **Create service**
2. Compute: **Launch type** = Fargate
3. Task definition: `subtitle-localization-api`
4. Service name: `subtitle-api`
5. Desired tasks: **1**
6. Networking:
   - Use default VPC + subnets
   - Security group: create new — allow **inbound TCP 5000** from the ALB security group (or temporarily from `0.0.0.0/0` for testing only)
   - **Public IP: ENABLED**
7. Load balancing:
   - Use load balancer type **Application Load Balancer**
   - Select `subtitle-alb`
   - Target group: `subtitle-tg`
   - Container: `subtitle-api:5000`
8. **Create service**

Wait **3–5 minutes**. Task status should become **RUNNING**.

---

## Step 1.9 — Test backend

Open in browser (replace with your ALB DNS):

```text
http://subtitle-alb-XXXX.ap-south-1.elb.amazonaws.com/api/health
```

Expected:

```json
{"status":"ok","service":"subtitle-localization-api"}
```

If it fails:

- ECS → cluster → service → **Tasks** → click task → **Logs** (CloudWatch)
- Common fix: wait 2 more minutes for container to start

---

# PHASE 2 — Frontend: AWS Amplify (30 minutes)

## Step 2.1 — Connect GitHub

1. Console → search **Amplify**
2. **Create new app** → **Host web application**
3. **GitHub** → authorize AWS → select repo `media-subtitle-localization`
4. Branch: **main**

---

## Step 2.2 — Build settings

Amplify should detect `amplify.yml` at repo root.

- **App name:** `subtitle-studio`
- **Root directory:** leave empty (amplify.yml points to `frontend`)

---

## Step 2.3 — Environment variable

Before deploy, expand **Advanced settings** → **Environment variables**:

| Variable | Value |
|----------|--------|
| `VITE_API_URL` | `http://YOUR-ALB-DNS-NAME` (no trailing slash) |

Example: `http://subtitle-alb-1234567890.ap-south-1.elb.amazonaws.com`

**Save and deploy.**

Wait ~5 minutes for build. Amplify gives you a URL like:

```text
https://main.d1234abcd.amplifyapp.com
```

---

## Step 2.4 — Fix CORS on backend

1. ECS → **Task definitions** → `subtitle-localization-api` → **Create new revision**
2. Find env var `CORS_ORIGINS` → change from `*` to your Amplify URL:

   `https://main.d1234abcd.amplifyapp.com`

3. **Create** revision
4. ECS → **Services** → `subtitle-api` → **Update service** → force new deployment → **Update**

---

## Step 2.5 — Test full app

1. Open Amplify URL
2. Top-right should show **API online** (green)
3. Upload a **short** video (30–60 seconds)
4. Select **English** (or other target language)
5. Wait for processing → Download subtitles

---

# PHASE 3 — After demo (save money)

Stop paying for the backend when not in use:

1. ECS → `subtitle-cluster` → service `subtitle-api` → **Update**
2. **Desired tasks: 0** → Update

To turn back on: set **Desired tasks: 1**.

Amplify frontend stays online (cheap/free tier).

---

# Quick reference — what each thing is

| Term | Simple meaning |
|------|----------------|
| **Docker** | Box that contains your backend + FFmpeg + AI |
| **ECR** | AWS storage for that box |
| **ECS Fargate** | AWS runs the box without you managing servers |
| **ALB** | Public URL that sends traffic to your box |
| **Amplify** | Hosts your React website |
| **Secrets Manager** | Safe place for Gemini API key |

---

# Troubleshooting

| Problem | What to do |
|---------|------------|
| `docker: command not found` | Start Docker Desktop |
| `aws: command not found` | Reinstall AWS CLI, reopen PowerShell |
| ECR push denied | Run `aws configure` again |
| ALB health check failing | Check ECS task logs; wait 3 min |
| **API offline** on Amplify | Wrong `VITE_API_URL` — redeploy Amplify |
| CORS error in browser | Update `CORS_ORIGINS` to exact Amplify URL |
| Tamil video fails | Rebuild Docker image (latest code has Tamil fix) |
| Too expensive | Set ECS desired tasks to **0** |

---

# Need help faster for tomorrow’s demo?

If AWS is too much right before a meeting, use **local + share screen**:

```powershell
.\scripts\start-backend.ps1
.\scripts\start-frontend.ps1
```

Open `http://localhost:5173` and demo on your laptop. Deploy to AWS when you have more time.

---

**Next file for advanced options:** [DEPLOYMENT-AWS.md](./DEPLOYMENT-AWS.md)
