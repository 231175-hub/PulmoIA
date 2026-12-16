$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
try {
  if (-not $env:JAVA_HOME -or -not (Test-Path "$env:JAVA_HOME\bin\java.exe")) {
    $info = java -XshowSettings:properties -version 2>&1 | ForEach-Object { "$_" }
    $line = $info | Where-Object { $_ -match '^\s*java.home\s*=' } | Select-Object -First 1
    if (-not $line) { throw 'No se encontro Java. Configura JAVA_HOME.' }
    $env:JAVA_HOME = ($line -split '=',2)[1].Trim()
  }
  $sdk = $env:ANDROID_HOME
  if (-not $sdk) { $sdk = $env:ANDROID_SDK_ROOT }
  if (-not $sdk) { $sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk' }
  if (-not (Test-Path "$sdk\platforms\android-35\android.jar")) { throw 'En Android Studio > SDK Manager instala Android SDK Platform 35 y Android SDK Build-Tools 35.0.0.' }
  $env:ANDROID_HOME = $sdk
  $env:ANDROID_SDK_ROOT = $sdk
  $base = Join-Path $env:LOCALAPPDATA 'PulmoIA-build-tools'
  New-Item -ItemType Directory -Force $base | Out-Null
  $gradle = Join-Path $base 'gradle-8.11.1\bin\gradle.bat'
  if (-not (Test-Path $gradle)) {
    $zip = Join-Path $base 'gradle-8.11.1-bin.zip'
    $url = 'https://services.gradle.org/distributions/gradle-8.11.1-bin.zip'
    Write-Host 'Descargando Gradle 8.11.1 desde el sitio oficial...'
    if (-not (Test-Path $zip)) {
       Invoke-WebRequest -UseBasicParsing $url -OutFile $zip
    }
    $hashFile = Join-Path $base 'gradle-8.11.1.sha256'
    Invoke-WebRequest -UseBasicParsing "$url.sha256" -OutFile $hashFile
    $expected = (Get-Content $hashFile -Raw).Trim()
    if ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected.ToLowerInvariant()) { Remove-Item $zip; throw 'El hash de Gradle no coincide.' }
    Expand-Archive -Path $zip -DestinationPath $base -Force
  }
  & $gradle --no-daemon --max-workers=2 assembleDebug
  if ($LASTEXITCODE -ne 0) { throw "Gradle termino con codigo $LASTEXITCODE" }
  Copy-Item 'app\build\outputs\apk\debug\app-debug.apk' 'PulmoIA-debug.apk' -Force
  Write-Host "APK generado: $PSScriptRoot\PulmoIA-debug.apk" -ForegroundColor Green
} catch { Write-Host $_ -ForegroundColor Red; exit 1 }
