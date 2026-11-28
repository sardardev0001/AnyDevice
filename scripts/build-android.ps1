$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\android')
if (Test-Path '.\gradlew.bat') { & .\gradlew.bat :app:assembleDebug } else { & gradle :app:assembleDebug }
if ($LASTEXITCODE -ne 0) { throw 'Android build failed' }
Write-Host 'APK: android\app\build\outputs\apk\debug\app-debug.apk'
