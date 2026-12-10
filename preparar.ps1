$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Check-Exit([string]$Mensaje) { if ($LASTEXITCODE -ne 0) { throw $Mensaje } }
if (!(Get-Command python -ErrorAction SilentlyContinue)) { throw 'Instala Python 3.12 o superior.' }
if (!(Get-Command npm -ErrorAction SilentlyContinue)) { throw 'Instala Node.js 22 o superior con npm.' }
if (!(Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    python -m venv .venv
    Check-Exit 'No se pudo crear el entorno Python.'
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r backend/requirements-dev.txt
Check-Exit 'No se pudieron instalar las dependencias de Python.'
Push-Location frontend
try {
    npm ci
    Check-Exit 'No se pudieron instalar las dependencias de la interfaz.'
    npm run build
    Check-Exit 'La compilacion de la interfaz fallo.'
} finally { Pop-Location }
if (!(Test-Path -LiteralPath '.env')) { Copy-Item -LiteralPath '.env.example' -Destination '.env' }
Push-Location backend
try {
    & $python -m pytest -q
    Check-Exit 'Hay pruebas fallidas.'
} finally { Pop-Location }
Write-Host 'Preparacion terminada. Completa .env, inicializa Supabase y ejecuta .\iniciar.ps1'
