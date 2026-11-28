$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
py -3.12 -m pip install pytest cryptography
if ($LASTEXITCODE -ne 0) { throw 'Test dependencies failed' }
py -3.12 -m pytest -q tests
exit $LASTEXITCODE
