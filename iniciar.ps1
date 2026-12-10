param([int]$Puerto = 8000, [switch]$SinNavegador)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Ejecuta primero .\preparar.ps1' }
& $python scripts/check_config.py
if ($LASTEXITCODE -ne 0) { throw 'Completa .env antes de iniciar la aplicacion.' }
if (!(Test-Path -LiteralPath 'frontend\dist\index.html')) { throw 'Ejecuta .\preparar.ps1 para compilar la interfaz.' }
Write-Host "DataChat AI: http://127.0.0.1:$Puerto"
if (!$SinNavegador) { Start-Process "http://127.0.0.1:$Puerto" }
Push-Location backend
try { & $python -m uvicorn app.main:app --host 127.0.0.1 --port $Puerto }
finally { Pop-Location }
