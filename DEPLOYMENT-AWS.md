# AWS Deployment Guide

> **New to AWS and Docker?** Start here → **[BEGINNER-AWS-GUIDE.md](./BEGINNER-AWS-GUIDE.md)**  
> Step-by-step from creating an AWS account to a live URL (no prior experience needed).

Deploy **frontend** and **backend** on AWS. Same split as Vercel/Render: static UI + Docker API with FFmpeg and WhisperX.

| Component | AWS service | Why |
|-----------|-------------|-----|
| React frontend | **Amplify Hosting** or **S3 + CloudFront** | Static files, global CDN |
| Flask + ML backend | **ECS Fargate** (Docker) | Long jobs, FFmpeg, WhisperX — **not Lambda** |

Estimated demo cost: **~$30–80/month** (Fargate 4 vCPU / 8 GB + ALB + Amplify). Stop the ECS service when not demoing to save money.

---

## Architecture

```text
User → CloudFront / Amplify → React (S3)
                ↓ API calls
         Application Load Balancer
                ↓
         ECS Fargate (Docker: FFmpeg + WhisperX + Flask)
                ↓
         Gemini API (external)
```

---

## Prerequisites

1. AWS account with CLI configured: `aws configure`
2. Docker Desktop installed
3. GitHub repo pushed (recommended)
4. `GEMINI_API_KEY` ready

---

## Part 1 — Backend (ECS Fargate + ECR)

### 1.1 Build and push Docker image

```powershell
cd C:\Users\Varshini\Projects\media-subtitle-localization\backend

$AWS_REGION = "ap-south-1"          # change to your region
$AWS_ACCOUNT = (aws sts get-caller-identity --query Account --output text)
$ECR_REPO = "subtitle-localization-api"

aws ecr create-repository --repository-name $ECR_REPO --region $AWS_REGION 2>$null

aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin "$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com"

docker build -t $ECR_REPO .
docker tag "${ECR_REPO}:latest" "$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/${ECR_REPO}:latest"
docker push "$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/${ECR_REPO}:latest"
```

First push takes **15–30 minutes** (PyTorch + WhisperX layers).

### 1.2 Create ECS cluster

```powershell
aws ecs create-cluster --cluster-name subtitle-cluster --region $AWS_REGION
```

### 1.3 Store Gemini key in Secrets Manager

```powershell
aws secretsmanager create-secret `
  --name subtitle/gemini-api-key `
  --secret-string "YOUR_GEMINI_API_KEY" `
  --region $AWS_REGION
```

Note the secret ARN from the output.

### 1.4 Register task definition

Edit `aws/ecs-task-definition.json`:

- Replace `ACCOUNT_ID`, `REGION`, `SECRET_ARN`
- Default: **4 vCPU, 8 GB RAM** (needed for WhisperX on CPU)

```powershell
aws ecs register-task-definition --cli-input-json file://aws/ecs-task-definition.json --region $AWS_REGION
```

### 1.5 Networking (if you don't have a VPC yet)

Use the **default VPC** for demos, or create:

- 2 public subnets (different AZs)
- Security group: allow **80/443** from `0.0.0.0/0`, **5000** from ALB only on tasks

### 1.6 Create ALB + target group + ECS service

**Console (easiest for first deploy):**

1. **EC2 → Load Balancers → Create ALB** (internet-facing, HTTP :80)
2. **Target group**: IP mode, port **5000**, health path **`/api/health`**
3. **ECS → Task definitions → subtitle-localization-api → Deploy → Create service**
   - Launch type: **Fargate**
   - Desired tasks: **1**
   - Load balancer: attach to target group
   - Public IP: **enabled** (default VPC)
4. Set idle timeout on ALB to **600 seconds** (Attributes → idle timeout)

Copy ALB DNS name, e.g. `http://subtitle-alb-123456789.ap-south-1.elb.amazonaws.com`

Test:

```powershell
curl http://YOUR-ALB-DNS/api/health
```

### 1.7 Environment variables (task definition)

| Variable | Value |
|----------|--------|
| `GEMINI_API_KEY` | From Secrets Manager (see task JSON) |
| `GEMINI_MODEL` | `gemini-2.0-flash` |
| `CORS_ORIGINS` | Your Amplify/CloudFront URL or `*` for demo |
| `WHISPER_MODEL` | `base` |
| `WHISPER_DEVICE` | `cpu` |
| `MAX_UPLOAD_SIZE` | `104857600` (100 MB for demo) |

---

## Part 2 — Frontend (Amplify — recommended)

### 2.1 Connect repo

1. **AWS Amplify → New app → Host web app → GitHub**
2. Select repository `media-subtitle-localization`
3. **Root directory:** `frontend`
4. Build settings: use repo file `amplify.yml` (auto-detected)

### 2.2 Environment variables (Amplify → Environment variables)

| Name | Value |
|------|--------|
| `VITE_API_URL` | `http://YOUR-ALB-DNS` (no trailing slash) |

Use **https** if you add ACM certificate on ALB.

### 2.3 Deploy

Amplify builds and gives you a URL like `https://main.d1234.amplifyapp.com`

Update ECS `CORS_ORIGINS` to that URL and redeploy the service.

---

## Part 2 (alternative) — Frontend S3 + CloudFront

```powershell
cd frontend
npm install
$env:VITE_API_URL = "http://YOUR-ALB-DNS"
npm run build

aws s3 mb s3://subtitle-studio-frontend-YOUR-NAME --region $AWS_REGION
aws s3 sync dist/ s3://subtitle-studio-frontend-YOUR-NAME --delete

aws cloudfront create-invalidation --distribution-id YOUR_DIST_ID --paths "/*"
```

Enable static website hosting on the bucket and point CloudFront to it. See AWS docs for OAI/OAC setup.

---

## Part 3 — HTTPS (recommended for company demo)

1. **ACM** → Request public certificate for `api.yourdomain.com` (same region as ALB)
2. Add **HTTPS listener** on ALB (443) with that certificate
3. Optional: `studio.yourdomain.com` → Amplify custom domain

Update `VITE_API_URL` to `https://api.yourdomain.com`

---

## Demo checklist

- [ ] `GET /api/health` on ALB returns `ok`
- [ ] Amplify app shows **API online**
- [ ] Upload short video (30–60 s)
- [ ] Tamil → English: select **English** as output
- [ ] Download SRT from Download center

---

## Cost saving

```powershell
# Scale down when not demoing
aws ecs update-service --cluster subtitle-cluster --service subtitle-api --desired-count 0 --region $AWS_REGION

# Scale up before demo
aws ecs update-service --cluster subtitle-cluster --service subtitle-api --desired-count 1 --region $AWS_REGION
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| 502 from ALB | Task still starting (Whisper model load); wait 2–3 min |
| OOM / task stopped | Increase task memory to 8192+ in task definition |
| CORS errors | Set `CORS_ORIGINS` to exact Amplify URL |
| Upload timeout | Increase ALB idle timeout to 600s |
| Tamil align error | Fixed in code — rebuild & push Docker image |

---

## Files in this repo

| File | Purpose |
|------|---------|
| `backend/Dockerfile` | ECS image (FFmpeg + WhisperX + Flask) |
| `aws/ecs-task-definition.json` | Fargate task template |
| `amplify.yml` | Amplify build for frontend |
| `DEPLOYMENT-AWS.md` | This guide |

For Vercel + Render instead, see [DEPLOYMENT.md](./DEPLOYMENT.md).
