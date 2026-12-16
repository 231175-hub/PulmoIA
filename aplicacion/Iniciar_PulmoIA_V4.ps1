$ErrorActionPreference = 'Stop'
$backend = Join-Path $PSScriptRoot 'PulmoIA_Backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'Falta entorno Python' }
$env:HF_HOME = Join-Path $backend 'cache\huggingface'
$env:HF_HUB_CACHE = 'D:\PulmoIA_Cache\hub'
$env:HF_XET_CACHE = 'D:\PulmoIA_Cache\xet'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
if (!(Test-Path (Join-Path $env:HF_HUB_CACHE 'models--google--hear-pytorch'))) { throw 'No se encontro cache HeAR en D:; no se descargara nada.' }
$ocupado = @(Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue)
if ($ocupado.Count -gt 0) { throw 'Puerto 8001 ocupado. Cierra el servidor anterior con Ctrl+C. No se detuvo ningun proceso.' }
Push-Location $backend
try {
    Write-Host 'Cargando V4. Deja esta terminal abierta.'
    & $python -X faulthandler -c "import audio_v4; print(audio_v4.prueba_hear(), flush=True); import uvicorn; uvicorn.run('api_v4:app', host='127.0.0.1', port=8001, workers=1)"
    if ($LASTEXITCODE -ne 0) { throw 'Servidor V4 terminado con error.' }
} finally { Pop-Location }
