$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (!(Test-Path '.venv\Scripts\python.exe')) { throw 'Run uv venv .venv and uv pip install -r api/requirements.txt first.' }
$server = Start-Process -FilePath '.venv\Scripts\python.exe' -ArgumentList '-m uvicorn api.main:app --host 127.0.0.1 --port 8000' -PassThru -WindowStyle Hidden
try { npm.cmd run dev } finally { if (!$server.HasExited) { Stop-Process -Id $server.Id } }
