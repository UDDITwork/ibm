# USPTO Patent Drafting Tool - Production Deployment

## Architecture

```
Vercel (Frontend) ──────► Cloud Run (API) ──────► Turso + Cloudinary + Pinecone
```

---

## Step 1: Set Up Services

| Service | URL | What You Need |
|---------|-----|---------------|
| Turso | turso.tech | DATABASE_URL + AUTH_TOKEN |
| Cloudinary | cloudinary.com | CLOUD_NAME + API_KEY + SECRET |
| Pinecone | pinecone.io | API_KEY (index: patent-drafting, 384 dim) |
| Anthropic | console.anthropic.com | API_KEY |
| Gemini | aistudio.google.com | API_KEY (optional) |

---

## Step 2: Deploy API to Cloud Run

```bash
# Login to GCP
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Enable services
gcloud services enable run.googleapis.com

# Deploy from api folder
cd api
gcloud run deploy patent-drafting-api \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --set-env-vars "TURSO_DATABASE_URL=libsql://xxx.turso.io" \
  --set-env-vars "TURSO_AUTH_TOKEN=xxx" \
  --set-env-vars "ANTHROPIC_API_KEY=xxx" \
  --set-env-vars "CLOUDINARY_CLOUD_NAME=xxx" \
  --set-env-vars "CLOUDINARY_API_KEY=xxx" \
  --set-env-vars "CLOUDINARY_API_SECRET=xxx" \
  --set-env-vars "PINECONE_API_KEY=xxx" \
  --set-env-vars "CORS_ORIGINS_STR=https://your-app.vercel.app"
```

---

## Step 3: Deploy Frontend to Vercel

```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
cd frontend
vercel --prod
```

In Vercel Dashboard → Settings → Environment Variables:
- `VITE_API_URL` = `https://patent-drafting-api-xxxxx-uc.a.run.app/api/v1`

---

## Step 4: Update CORS

```bash
gcloud run services update patent-drafting-api \
  --region us-central1 \
  --set-env-vars "CORS_ORIGINS_STR=https://your-app.vercel.app"
```

---

## Health Check

```bash
curl https://your-api.run.app/health
```

---

## View Logs

```bash
gcloud run logs read --service patent-drafting-api --region us-central1
```
