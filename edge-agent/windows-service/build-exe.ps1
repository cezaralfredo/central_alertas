# ==============================================================================
# Gera o executável único invisível (qos-edge-agent.exe) via PyInstaller
# Assim não é necessário instalar Python nos computadores dos postos!
# ==============================================================================
$ErrorActionPreference = "Stop"
$AgentRoot = Split-Path -Parent $PSScriptRoot
Set-Location $AgentRoot

Write-Host "Instalando PyInstaller e gerando qos-edge-agent.exe (sem janela de console)..." -ForegroundColor Cyan
python -m pip install -q pyinstaller -r requirements.txt
python -m PyInstaller --noconfirm --onefile --noconsole --name "qos-edge-agent" agent/runner.py

Write-Host "Pronto! Executável gerado em: $AgentRoot\dist\qos-edge-agent.exe" -ForegroundColor Green
