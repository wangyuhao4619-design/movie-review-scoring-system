param([switch]$Train)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
# Keep this script ASCII-only: Windows PowerShell reads UTF-8 without BOM as
# the system code page. Build user-specific paths from environment variables.
$runtimeCandidates = @(
    (Join-Path $PSScriptRoot '.venv/Scripts/python.exe'),
    (Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
)
$systemPython = Get-Command python -ErrorAction SilentlyContinue
if ($systemPython) { $runtimeCandidates += $systemPython.Source }
$projectPython = $null
foreach ($candidate in $runtimeCandidates) {
    if (-not (Test-Path -LiteralPath $candidate)) { continue }
    try {
        $abi = & $candidate -c "import sys, struct; print(str(sys.version_info.major) + '.' + str(sys.version_info.minor) + '-' + str(struct.calcsize('P') * 8))" 2>$null
        if ($LASTEXITCODE -eq 0 -and "$abi".Trim() -eq '3.12-64') {
            $projectPython = $candidate
            break
        }
    } catch { continue }
}
if (-not $projectPython) {
    throw 'This project requires 64-bit Python 3.12 for the bundled .deps packages. No compatible interpreter was found. Do not start it with Python 3.14.'
}
$env:PYTHONPATH = Join-Path $PSScriptRoot '.deps'
$env:PYTHONNOUSERSITE = '1'
Write-Host "Project Python: $projectPython"
& $projectPython -c "import bootstrap; import numpy, pandas, scipy, sklearn, streamlit; print('Dependency check passed. NumPy ' + numpy.__version__)"
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed; the website was not started.' }
if ($Train) { & $projectPython scripts/train_baseline.py; exit $LASTEXITCODE }
if (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'models/current.joblib')) {
    & $projectPython -c "import bootstrap; from src.core import Analyzer; a=Analyzer(); a.predict(['\u5267\u60c5\u7cbe\u5f69']); print('Model check passed: ' + a.version)"
    if ($LASTEXITCODE -ne 0) { throw 'Model check failed; the website was not started.' }
}
& $projectPython -m streamlit run app.py --global.developmentMode false --server.address 127.0.0.1 --server.headless true --browser.gatherUsageStats false
exit $LASTEXITCODE

