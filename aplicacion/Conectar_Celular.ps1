param([switch]$Instalar)
$ErrorActionPreference = 'Stop'
$adb = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
if (-not (Test-Path $adb)) { throw 'No se encontro adb.exe.' }
function Dispositivos {
    $lines = & $adb devices
    if ($LASTEXITCODE -ne 0) { throw 'ADB no responde.' }
    @($lines | ForEach-Object { if ($_ -match '^([^\s]+)\s+device\s*$') { $Matches[1] } })
}
$devices = @(Dispositivos)
if ($devices.Count -eq 0) {
    Write-Host 'En el celular activa Depuracion inalambrica y mira Direccion IP y puerto.'
    Write-Host 'Usa el puerto de conexion, NO el de vinculacion. USB tambien es valido.'
    $address = Read-Host 'IP:puerto actual (Enter para cancelar)'
    if ([string]::IsNullOrWhiteSpace($address)) { throw 'Conexion cancelada. Ejecuta este script cuando este listo el celular.' }
    & $adb connect ($address.Trim())
    $devices = @(Dispositivos)
}
if ($devices.Count -eq 0) { throw 'No hay dispositivo autorizado. Comprueba la red y el puerto actual.' }
if ($devices.Count -gt 1) {
    $devices | ForEach-Object { Write-Host $_ }
    $serial = Read-Host 'Escribe el identificador exacto del celular'
    if ($devices -notcontains $serial) { throw 'Dispositivo no valido.' }
} else { $serial = $devices[0] }
if ($Instalar) {
    $apk = Join-Path $PSScriptRoot 'PulmoIA_Android\PulmoIA-debug.apk'
    if (-not (Test-Path $apk)) { throw 'No se encontro APK compilado.' }
    & $adb -s $serial install -r $apk
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la instalacion. No se inicia el servidor.' }
}
& $adb -s $serial reverse tcp:8000 tcp:8001
if ($LASTEXITCODE -ne 0) { throw 'No se pudo configurar adb reverse.' }
& $adb -s $serial reverse --list
if ($LASTEXITCODE -ne 0) { throw 'No se pudo verificar adb reverse.' }
Write-Host 'Celular conectado. Puerto 8000 del celular -> 8001 del PC.' -ForegroundColor Green
