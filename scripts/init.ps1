param([switch]$VerifyOnly)
$ErrorActionPreference = 'Stop'
$prepare = Join-Path $PSScriptRoot 'prepare.py'
if ($VerifyOnly) {
    python $prepare --verify-only
} else {
    python $prepare
}
if ($LASTEXITCODE) { throw 'upstream initialization or verification failed' }
Write-Output 'Active upstream revision and integration patch verified.'
