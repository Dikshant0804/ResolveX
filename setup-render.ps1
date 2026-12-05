# ResolveX Render Deployment Helper Script
# This script prepares everything for Render deployment

Write-Host "🚀 ResolveX Render Deployment Setup" -ForegroundColor Green
Write-Host "===================================`n" -ForegroundColor Green

# Step 1: Generate SECRET_KEY
Write-Host "📝 Generating SECRET_KEY for JWT..." -ForegroundColor Cyan
$secretKey = [Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
Write-Host "✅ Generated SECRET_KEY:" -ForegroundColor Green
Write-Host $secretKey
Write-Host "`n💾 Copy this key and save it to your Render environment variables!`n" -ForegroundColor Yellow

# Step 2: Check GitHub remote
Write-Host "🔗 Checking GitHub remote..." -ForegroundColor Cyan
$remoteUrl = git remote get-url origin
Write-Host "✅ GitHub Remote: $remoteUrl`n" -ForegroundColor Green

# Step 3: Git status
Write-Host "📊 Git Status:" -ForegroundColor Cyan
git status
Write-Host ""

# Step 4: Deployment instructions
Write-Host "📋 NEXT STEPS FOR RENDER DEPLOYMENT:" -ForegroundColor Magenta
Write-Host "=====================================`n" -ForegroundColor Magenta

Write-Host "1️⃣  Sign up for Render:" -ForegroundColor Yellow
Write-Host "   → https://render.com`n"

Write-Host "2️⃣  Create PostgreSQL Database:" -ForegroundColor Yellow
Write-Host "   → Render Dashboard → New → Database → PostgreSQL"
Write-Host "   → Name: resolvex-db"
Write-Host "   → Database: resolvex"
Write-Host "   → User: resolvex_user"
Write-Host "   → Copy the Internal Database URL`n"

Write-Host "3️⃣  Deploy Backend:" -ForegroundColor Yellow
Write-Host "   → Render Dashboard → New → Web Service"
Write-Host "   → Connect GitHub: Dikshant0804/ResolveX"
Write-Host "   → Name: resolvex-backend"
Write-Host "   → Environment: Python 3"
Write-Host "   → Build: cd backend && pip install -r requirements.txt && python -m app.seed"
Write-Host "   → Start: cd backend && uvicorn app.main:app --host 0.0.0.0 --port `$PORT"
Write-Host "   → Env Variables:"
Write-Host "      • DATABASE_URL = [your postgresql url]"
Write-Host "      • SECRET_KEY = $secretKey"
Write-Host "      • LLM_PROVIDER = mock`n"

Write-Host "4️⃣  Deploy Frontend:" -ForegroundColor Yellow
Write-Host "   → Render Dashboard → New → Web Service"
Write-Host "   → Connect GitHub: Dikshant0804/ResolveX"
Write-Host "   → Name: resolvex-frontend"
Write-Host "   → Environment: Node"
Write-Host "   → Build: cd frontend && npm install && npm run build"
Write-Host "   → Start: cd frontend && npm start"
Write-Host "   → Env Variables:"
Write-Host "      • NEXT_PUBLIC_API_URL = https://resolvex-backend.onrender.com/api/v1`n"

Write-Host "5️⃣  Verify Deployment:" -ForegroundColor Yellow
Write-Host "   → Health: https://resolvex-backend.onrender.com/health"
Write-Host "   → Docs: https://resolvex-backend.onrender.com/docs"
Write-Host "   → Frontend: https://resolvex-frontend.onrender.com`n"

Write-Host "6️⃣  Test Login:" -ForegroundColor Yellow
Write-Host "   → Email: alice@example.com"
Write-Host "   → Password: password123`n"

Write-Host "📚 For detailed instructions, see: RENDER_DEPLOY_CHECKLIST.md" -ForegroundColor Magenta
Write-Host "📚 For troubleshooting, see: DEPLOY.md`n" -ForegroundColor Magenta

Write-Host "✨ Ready to deploy! Open https://render.com and follow the steps above." -ForegroundColor Green
