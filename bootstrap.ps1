# GameDevHub bootstrap. Arguments are forwarded unchanged to setup.py.
$ErrorActionPreference = 'Stop'

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error 'Git is required on PATH. Install Git, then open a new terminal.'
}

$forward = @($args)
$runner = $null
$prefix = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>$null
    if ($LASTEXITCODE -eq 0) {
        $runner = 'py'
        $prefix = @('-3')
    }
}
if (-not $runner -and (Get-Command python -ErrorAction SilentlyContinue)) {
    & python -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>$null
    if ($LASTEXITCODE -eq 0) { $runner = 'python' }
}
if (-not $runner) {
    Write-Error 'Python 3.11 or newer is required. Install Python, then open a new terminal.'
}

& $runner @prefix (Join-Path $PSScriptRoot 'setup.py') @forward
exit $LASTEXITCODE
