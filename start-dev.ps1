# Script rapido para subir a Central API (porta 8000) e o Dashboard NOC (porta 3000) no Windows
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Iniciando QOS Tec Central API em http://localhost:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\central-api'; & '$Root\.venv\Scripts\uvicorn.exe' app.main:app --reload --port 8000"

Write-Host "Iniciando QOS Tec Dashboard Web em http://localhost:3000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\dashboard'; npm run dev"

Write-Host "Pronto! Acesse http://localhost:3000 no navegador." -ForegroundColor Yellow
