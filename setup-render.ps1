# ResolveX Render Deployment Helper Script

Write-Host ""
Write-Host "ResolveX Render Deployment Setup" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Green
Write-Host ""

# Generate SECRET_KEY using Python
Write-Host "Generating SECRET_KEY for JWT..." -ForegroundColor Cyan
$secretKey = python -c "import secrets; import base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"
Write-Host "Generated SECRET_KEY:" -ForegroundColor Green
Write-Host $secretKey -ForegroundColor Yellow
Write-Host ""
Write-Host "IMPORTANT: Copy and save this key!" -ForegroundColor Red
Write-Host ""

# Check GitHub remote
Write-Host "GitHub Repository:" -ForegroundColor Cyan
git remote get-url origin
Write-Host ""

# Deployment instructions
Write-Host "NEXT STEPS FOR RENDER DEPLOYMENT:" -ForegroundColor Magenta
Write-Host "=================================" -ForegroundColor Magenta
Write-Host ""

Write-Host "1. Sign up for Render" -ForegroundColor Yellow
Write-Host "   https://render.com"
Write-Host ""

Write-Host "2. Create PostgreSQL Database" -ForegroundColor Yellow
Write-Host "   - Render Dashboard > New > Database > PostgreSQL"
Write-Host "   - Name: resolvex-db"
Write-Host "   - Database: resolvex"
Write-Host "   - User: resolvex_user"
Write-Host "   - Save the Internal Database URL"
Write-Host ""

Write-Host "3. Deploy Backend Service" -ForegroundColor Yellow
Write-Host "   - Render Dashboard > New > Web Service"
Write-Host "   - Connect GitHub: Dikshant0804/ResolveX"
Write-Host "   - Name: resolvex-backend"
Write-Host "   - Environment: Python 3"
Write-Host "   - Build Command:"
Write-Host "     cd backend && pip install -r requirements.txt && python -m app.seed"
Write-Host "   - Start Command:"
Write-Host "     cd backend && uvicorn app.main:app --host 0.0.0.0 --port PORT"
Write-Host "   - Environment Variables:"
Write-Host "     DATABASE_URL = [PostgreSQL URL from step 2]"
Write-Host "     SECRET_KEY = $secretKey"
Write-Host "     LLM_PROVIDER = mock"
Write-Host ""

Write-Host "4. Deploy Frontend Service" -ForegroundColor Yellow
Write-Host "   - Render Dashboard > New > Web Service"
Write-Host "   - Connect GitHub: Dikshant0804/ResolveX"
Write-Host "   - Name: resolvex-frontend"
Write-Host "   - Environment: Node"
Write-Host "   - Build Command:"
Write-Host "     cd frontend && npm install && npm run build"
Write-Host "   - Start Command:"
Write-Host "     cd frontend && npm start"
Write-Host "   - Environment Variables:"
Write-Host "     NEXT_PUBLIC_API_URL = https://resolvex-backend.onrender.com/api/v1"
Write-Host ""

Write-Host "5. Test Your Deployment" -ForegroundColor Yellow
Write-Host "   - Health: https://resolvex-backend.onrender.com/health"
Write-Host "   - Docs: https://resolvex-backend.onrender.com/docs"
Write-Host "   - Frontend: https://resolvex-frontend.onrender.com"
Write-Host ""

Write-Host "6. Login with Test Account" -ForegroundColor Yellow
Write-Host "   - Email: alice@example.com"
Write-Host "   - Password: password123"
Write-Host ""

Write-Host "For detailed help, see:" -ForegroundColor Magenta
Write-Host "  - RENDER_DEPLOY_CHECKLIST.md (complete step-by-step guide)"
Write-Host "  - DEPLOYMENT_SUMMARY.md (overview and FAQ)"
Write-Host "  - DEPLOY.md (troubleshooting)"
Write-Host ""
