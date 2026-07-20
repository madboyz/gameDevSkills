$ErrorActionPreference = "Stop"

$testFile = Join-Path $PSScriptRoot "invoke_imagegen.tests.ps1"
& powershell -NoProfile -ExecutionPolicy Bypass -File $testFile
exit $LASTEXITCODE
