$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\desktop')
if (!(Test-Path '.venv\Scripts\python.exe')) { py -3.12 -m venv .venv; if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 is required' } }
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt 'pyinstaller>=6.11,<7'
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& $python -m PyInstaller --noconfirm --windowed --onedir --name AnyDevice --collect-submodules pynput main.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
Write-Host 'Portable executable: desktop\dist\AnyDevice\AnyDevice.exe (keep the entire folder)'
