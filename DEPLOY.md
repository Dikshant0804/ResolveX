# Deployment Guide: ResolveX on Render

This guide walks through deploying ResolveX (FastAPI backend + Next.js frontend + PostgreSQL) on Render.

---

## Prerequisites

1. **GitHub Account** – Render deploys directly from GitHub repositories
2. **Render Account** – Sign up at [render.com](https://render.com)
3. **Git** – Already configured with your project

---

## Step 1: Push Code to GitHub

1. Initialize git repository (if not already done):
   ```bash
   cd c:\Users\dikshant\Desktop\dev\ResolveX
   git init
   git add .
   git commit -m "Initial commit: ResolveX deployment-ready"
   ```

2. Create a new GitHub repository at [github.com/new](https://github.com/new)

3. Push to GitHub:
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/ResolveX.git
   git branch -M main
   git push -u origin main
   ```

---

## Step 2: Create Render Services

### 2a. PostgreSQL Database

1. Log in to [render.com](https://render.com)
2. Click **"Create"** → **"Database"** → **"PostgreSQL"**
3. Fill in:
   - **Name**: `resolvex-db`
   - **Database**: `resolvex`
   - **User**: `resolvex_user`
   - **Plan**: Free (or Starter)
4. Click **"Create Database"**
5. Copy the **Internal Database URL** (you'll need this for the backend)

### 2b. Backend Service (FastAPI)

1. Click **"Create"** → **"Web Service"**
2. Connect your GitHub repository
3. Configure:
   - **Name**: `resolvex-backend`
   - **Environment**: `Python 3`
   - **Build Command**: `cd backend && pip install -r requirements.txt && python -m app.seed`
   - **Start Command**: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Plan**: Free (or Starter)

4. Add Environment Variables:
   ```
   DATABASE_URL = postgresql://resolvex_user:PASSWORD@HOST:PORT/resolvex
   SECRET_KEY = (generate a strong random key)
   LLM_PROVIDER = mock
   OPENAI_API_KEY = (optional, for future LLM integration)
   GEMINI_API_KEY = (optional, for future LLM integration)
   ```
   *(Copy DATABASE_URL from Step 2a)*

5. Click **"Create Web Service"**
6. Copy the backend URL (e.g., `https://resolvex-backend.onrender.com`)

### 2c. Frontend Service (Next.js)

1. Click **"Create"** → **"Web Service"**
2. Connect your GitHub repository
3. Configure:
   - **Name**: `resolvex-frontend`
   - **Environment**: `Node`
   - **Build Command**: `cd frontend && npm install && npm run build`
   - **Start Command**: `cd frontend && npm start`
   - **Plan**: Free (or Starter)

4. Add Environment Variables:
   ```
   NEXT_PUBLIC_API_URL = https://resolvex-backend.onrender.com/api/v1
   ```
   *(Use the backend URL from Step 2b)*

5. Click **"Create Web Service"**
6. Copy the frontend URL (e.g., `https://resolvex-frontend.onrender.com`)

---

## Step 3: Verify Deployment

1. **Health Check**: Visit `https://resolvex-backend.onrender.com/health`
   - Should return: `{"status": "healthy", "service": "...", "database": "connected"}`

2. **API Docs**: Visit `https://resolvex-backend.onrender.com/docs`
   - Swagger UI should load

3. **Frontend**: Visit `https://resolvex-frontend.onrender.com`
   - Your React application should load

4. **Test Login**: Use pre-seeded credentials:
   - Email: `alice@example.com`
   - Password: `password123`

---

## Step 4: Enable HTTPS & Custom Domain (Optional)

1. In Render dashboard, go to your service
2. Settings → **"Custom Domain"**
3. Add your domain and follow DNS configuration

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| **502 Bad Gateway** | Check backend logs: Render dashboard → Logs. Verify DATABASE_URL is correct. |
| **Database Connection Failed** | Ensure DATABASE_URL uses the **Internal URL** from PostgreSQL service. |
| **Frontend Can't Reach Backend** | Verify `NEXT_PUBLIC_API_URL` is set correctly in frontend env vars. |
| **Seed Data Not Loading** | Add `python -m app.seed` to Build Command. |
| **Static Files Missing** | Frontend build must run first; check build logs in Render. |

---

## Important Notes

### Free Tier Limits (Render)
- Services spin down after 15 minutes of inactivity (cold starts ~30s)
- PostgreSQL free tier: 256 MB storage
- Recommended to upgrade to Starter plan for production

### Environment Variables
- **Never** commit `.env` file to GitHub
- Always use Render's **Environment Variables** section
- Keep `SECRET_KEY` private and strong

### Database Migrations
- Currently seeded on first deployment
- For production updates, SSH into Render service or add migration commands

---

## Local Development vs Production

| Config | Local | Render |
|--------|-------|--------|
| **Database** | SQLite | PostgreSQL |
| **API URL** | `http://localhost:8000` | `https://resolvex-backend.onrender.com` |
| **SECRET_KEY** | Dev key (default) | Strong production key (env var) |
| **CORS** | Localhost | Frontend domain |

---

## Next Steps

1. ✅ Set up services and deploy
2. ✅ Seed database with test data
3. ✅ Verify all endpoints work
4. 📧 Set up LLM integration (OpenAI/Gemini) if needed
5. 🔐 Add custom domain & SSL certificate
6. 📊 Monitor performance in Render dashboard

---

## Support

For issues:
- **Render Docs**: [render.com/docs](https://render.com/docs)
- **FastAPI Docs**: [fastapi.tiangolo.com](https://fastapi.tiangolo.com)
- **Next.js Docs**: [nextjs.org/docs](https://nextjs.org/docs)
