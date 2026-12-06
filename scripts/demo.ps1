# Demo completa en Windows (PowerShell): venv + dependencias + API + frontend.
# Uso:  powershell -ExecutionPolicy Bypass -File scripts\demo.ps1 [-Mock] [-NoApp] [-ApiPort 8000] [-AppPort 5173]
# Ctrl+C cierra la API y el frontend.
param([switch]$Mock, [switch]$NoApp, [int]$ApiPort = 8000, [int]$AppPort = 5173)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($m) { Write-Host "> $m" -ForegroundColor Cyan }
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) { throw "No encuentro Python (instala Python 3.11+ desde python.org y marca 'Add to PATH')" }

if (-not (Test-Path ".venv\Scripts\python.exe")) { Say "Creando entorno virtual"; & $py.Source -m venv .venv }
$venvPy = ".venv\Scripts\python.exe"
$sha = (Get-FileHash requirements.txt -Algorithm SHA1).Hash
$stamp = ".venv\.requirements.sha"
if (-not (Test-Path $stamp) -or (Get-Content $stamp) -ne $sha) {
  Say "Instalando dependencias de Python"
  & $venvPy -m pip install -q --upgrade pip
  & $venvPy -m pip install -q -r requirements.txt
  Set-Content $stamp $sha
}

if ($Mock -or -not (Test-Path "data\network.geojson")) { $env:DATA_DIR = "$Root\data\mock" } else { $env:DATA_DIR = "$Root\data" }

Say "Levantando la API en http://localhost:$ApiPort"
$api = Start-Process -PassThru -NoNewWindow $venvPy -ArgumentList "-m","uvicorn","api.main:app","--port","$ApiPort","--log-level","warning"
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
  try { Invoke-RestMethod "http://localhost:$ApiPort/health" | Out-Null; $ok = $true; break } catch { Start-Sleep -Milliseconds 500 }
}
if (-not $ok) { Stop-Process $api -ErrorAction SilentlyContinue; throw "La API no respondió en 30 s" }

$app = $null
if (-not $NoApp -and (Test-Path "app\package.json")) {
  if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "No encuentro npm (instala Node 20+) o usa -NoApp" }
  Push-Location app
  if (-not (Test-Path "node_modules")) { Say "Instalando dependencias del frontend"; npm install --silent }
  $env:VITE_API_URL = "http://localhost:$ApiPort"; $env:VITE_WS_URL = "ws://localhost:$ApiPort/sim/stream"
  $app = Start-Process -PassThru -NoNewWindow npm.cmd -ArgumentList "run","dev","--","--port","$AppPort","--strictPort"
  Pop-Location
}

Write-Host "`n  Demo corriendo`n     API:      http://localhost:$ApiPort  (docs: /docs)" -ForegroundColor Green
if ($app) { Write-Host "     Frontend: http://localhost:$AppPort" -ForegroundColor Green }
Write-Host "     Ctrl+C para cerrar.`n"
try { Wait-Process -Id $api.Id } finally {
  taskkill /PID $api.Id /T /F 2>$null | Out-Null
  if ($app) { taskkill /PID $app.Id /T /F 2>$null | Out-Null }  # incluye el proceso de Vite
}
