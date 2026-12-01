$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$candidates = @(
    (Join-Path $PSScriptRoot '.venv/Scripts/python.exe'),
    (Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
)
$command = Get-Command python -ErrorAction SilentlyContinue
if ($command) { $candidates += $command.Source }
$semanticPython = $null
foreach ($candidate in $candidates) {
    if (-not (Test-Path -LiteralPath $candidate)) { continue }
    $abi = & $candidate -c "import sys, struct; print(str(sys.version_info.major)+'.'+str(sys.version_info.minor)+'-'+str(struct.calcsize('P')*8))" 2>$null
    if ($LASTEXITCODE -eq 0 -and "$abi".Trim() -eq '3.12-64') { $semanticPython = $candidate; break }
}
if (-not $semanticPython) { throw '64-bit Python 3.12 is required.' }
& $semanticPython -m pip install --target .ml_deps --no-deps torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { throw 'CPU torch installation failed.' }
$packages = Get-Content -LiteralPath 'requirements-semantic.txt' | Where-Object { $_ -and -not $_.StartsWith('#') -and -not $_.StartsWith('torch==') }
& $semanticPython -m pip install --target .ml_deps --no-deps @packages --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { throw 'Semantic dependency installation failed.' }
Write-Host 'Semantic dependencies installed. Start the website with run.ps1.'
