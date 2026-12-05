# ✅ Render Deployment Checklist

**Repository**: https://github.com/Dikshant0804/ResolveX

---

## Phase 1: Render Account Setup

- [ ] Sign up for Render: https://render.com
- [ ] Link GitHub account to Render (authorize OAuth)
- [ ] Generate a **strong random SECRET_KEY** for JWT:
  ```bash
  # On PowerShell, run this to generate:
  [Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
  ```
  Save this key — you'll need it for environment variables.

---

## Phase 2: Create PostgreSQL Database

**On Render Dashboard:**

1. Click **"New +"** → **"Database"** → **"PostgreSQL"**

2. Fill in:
   - **Name**: `resolvex-db`
   - **Database**: `resolvex`
   - **User**: `resolvex_user`
   - **Region**: Choose closest to you
   - **PostgreSQL Version**: 15
   - **Plan**: Free (or Starter for production)

3. Click **"Create Database"**

4. ⏳ Wait for database to initialize (~2 min)

5. **Copy the Internal Database URL** from the database page:
   - Look for "Connections" section
   - Copy the full `postgresql://...` URL
   - Save it somewhere — you'll use it in Phase 3

**Expected format:**
```
postgresql://resolvex_user:PASSWORD@dpg-xxxxx.render.internal:5432/resolvex
```

---

## Phase 3: Deploy Backend (FastAPI)

**On Render Dashboard:**

1. Click **"New +"** → **"Web Service"**

2. **Connect Repository**:
   - Find `Dikshant0804/ResolveX`
   - Click "Connect"

3. **Configure Web Service**:

   | Field | Value |
   |-------|-------|
   | **Name** | `resolvex-backend` |
   | **Environment** | `Python 3` |
   | **Region** | Same as database |
   | **Branch** | `main` |
   | **Build Command** | `cd backend && pip install -r requirements.txt && python -m app.seed` |
   | **Start Command** | `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | **Plan** | Free (or Starter) |

4. **Add Environment Variables** (click "Advanced" → "Add Environment Variable"):

   ```
   DATABASE_URL = [PASTE POSTGRESQL URL FROM PHASE 2]
   SECRET_KEY = [PASTE SECRET_KEY FROM PHASE 1]
   LLM_PROVIDER = mock
   OPENAI_API_KEY = (leave empty for now)
   GEMINI_API_KEY = (leave empty for now)
   ```

5. Click **"Create Web Service"**

6. ⏳ Wait for deployment (~3-5 min)

7. **Verify Backend Deployed**:
   - Go to your service dashboard
   - Copy the **Backend URL** from top (e.g., `https://resolvex-backend.onrender.com`)
   - Visit: `https://resolvex-backend.onrender.com/health`
   - Should see: `{"status": "healthy", "service": "...", "database": "connected"}`
   - Visit: `https://resolvex-backend.onrender.com/docs` for Swagger UI

   **If error**: Check "Logs" tab for details

---

## Phase 4: Deploy Frontend (Next.js)

**On Render Dashboard:**

1. Click **"New +"** → **"Web Service"**

2. **Connect Repository**:
   - Find `Dikshant0804/ResolveX`
   - Click "Connect"

3. **Configure Web Service**:

   | Field | Value |
   |-------|-------|
   | **Name** | `resolvex-frontend` |
   | **Environment** | `Node` |
   | **Region** | Same as backend |
   | **Branch** | `main` |
   | **Build Command** | `cd frontend && npm install && npm run build` |
   | **Start Command** | `cd frontend && npm start` |
   | **Plan** | Free (or Starter) |

4. **Add Environment Variables**:

   ```
   NEXT_PUBLIC_API_URL = https://resolvex-backend.onrender.com/api/v1
   ```
   *(Replace with your actual backend URL from Phase 3)*

5. Click **"Create Web Service"**

6. ⏳ Wait for deployment (~3-5 min)

7. **Verify Frontend Deployed**:
   - Copy the **Frontend URL** from dashboard (e.g., `https://resolvex-frontend.onrender.com`)
   - Visit: `https://resolvex-frontend.onrender.com`
   - Should load the React app

   **If blank page**: Check browser console for errors, check Render "Logs" tab

---

## Phase 5: End-to-End Testing

### ✅ Test 1: Health Check
```
GET https://resolvex-backend.onrender.com/health
Expected: {"status": "healthy", "service": "...", "database": "connected"}
```

### ✅ Test 2: API Documentation
```
Visit: https://resolvex-backend.onrender.com/docs
Expected: Swagger UI loads with all endpoints
```

### ✅ Test 3: Frontend Loads
```
Visit: https://resolvex-frontend.onrender.com
Expected: Web interface visible
```

### ✅ Test 4: Customer Login
```
Email: alice@example.com
Password: password123
Expected: Dashboard loads, can view orders
```

### ✅ Test 5: Support Staff Login
```
Email: support@example.com
Password: agent123
Expected: Escalation queue visible
```

### ✅ Test 6: Create Support Ticket
```
1. Login as alice@example.com
2. Create new support ticket
3. Send a message to AI agent
4. AI should respond
Expected: Message appears in chat
```

---

## Phase 6: Troubleshooting

| Issue | Solution |
|-------|----------|
| **502 Bad Gateway** | Backend crashed. Check "Logs" tab. Likely: DATABASE_URL missing or wrong. |
| **Database Connection Error** | Verify DATABASE_URL is the **Internal** PostgreSQL URL (not External). |
| **Frontend Blank Page** | Check browser console (F12). Frontend build may have failed — check "Logs". |
| **CORS Error in Console** | Verify NEXT_PUBLIC_API_URL matches your backend URL exactly. |
| **Seed Data Not Loaded** | Ensure `python -m app.seed` is in Build Command. Restart service. |
| **Cold Start Slow** | Free tier services sleep after 15min inactivity. Expected on first visit (30s delay). |

**To view logs:**
- Render dashboard → Select service → "Logs" tab → Check latest entries

---

## Phase 7: Custom Domain (Optional)

If you want `yourapp.com` instead of `yourapp.onrender.com`:

1. Register domain on GoDaddy, Namecheap, etc.
2. Render dashboard → Service → Settings → "Custom Domain"
3. Add your domain
4. Follow DNS configuration instructions
5. SSL certificate auto-generated ✅

---

## 📊 Final Summary

After deployment, you'll have:

| Service | URL | Status |
|---------|-----|--------|
| **Frontend** | `https://resolvex-frontend.onrender.com` | ✅ Live |
| **Backend API** | `https://resolvex-backend.onrender.com` | ✅ Live |
| **Database** | PostgreSQL (Render managed) | ✅ Connected |
| **Docs** | `https://resolvex-backend.onrender.com/docs` | ✅ Available |

**Total Time**: ~15-20 minutes

---

## 🚀 Quick Reference URLs

After deployment:

```
Frontend:     https://resolvex-frontend.onrender.com
API Docs:     https://resolvex-backend.onrender.com/docs
API Health:   https://resolvex-backend.onrender.com/health
GitHub:       https://github.com/Dikshant0804/ResolveX
```

**Test Accounts:**
```
Customer:     alice@example.com / password123
Support:      support@example.com / agent123
```

---

## 💾 Backups & Monitoring

1. **Database Backups**: Render auto-backups PostgreSQL (retention based on plan)
2. **Monitoring**: Render dashboard shows CPU, memory, disk usage
3. **Alerts**: Set up email alerts in Render settings if needed

---

## ❌ When NOT to Use Free Tier

- **Production traffic** (>100 requests/sec)
- **Large database** (>256 MB)
- **Always-on requirement** (free tier auto-sleeps)
- **Multiple concurrent users** (upgrade to Starter)

Upgrade path: Render dashboard → Service → Settings → "Plan" → Choose Starter ($12/month)

---

**Status**: ✅ Ready to deploy!

Next step: Follow Phase 1 above and begin deployment.
