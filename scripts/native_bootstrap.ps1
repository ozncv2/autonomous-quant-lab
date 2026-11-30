param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$BootstrapArguments
)

$ErrorActionPreference = "Stop"
$NativeRepository = Split-Path -Parent $PSScriptRoot
$NativePython = Join-Path $NativeRepository ".venv\Scripts\python.exe"
Set-Location -LiteralPath $NativeRepository

if (-not (Test-Path $NativePython)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $NativePythonSelector = "-3"
        & py $NativePythonSelector -c 'import sys; sys.exit(int(sys.version_info < (3, 13)))'
        if ($LASTEXITCODE -ne 0) {
            $NativePythonSelector = "-3.13"
            & py $NativePythonSelector -c 'import sys; sys.exit(int(sys.version_info < (3, 13)))'
            if ($LASTEXITCODE -ne 0) { throw "Python 3.13 or newer is required" }
        }
        & py $NativePythonSelector -m venv (Join-Path $NativeRepository ".venv")
    } else {
        & python -c 'import sys; sys.exit(int(sys.version_info < (3, 13)))'
        if ($LASTEXITCODE -ne 0) { throw "Python 3.13 or newer is required" }
        & python -m venv (Join-Path $NativeRepository ".venv")
    }
    if ($LASTEXITCODE -ne 0) { throw "Native Python environment could not be created" }
}

& $NativePython -c 'import sys; sys.exit(int(sys.version_info < (3, 13)))'
if ($LASTEXITCODE -ne 0) { throw "Invalid native Python version" }
& $NativePython -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    & $NativePython -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw "pip could not be prepared in the native environment" }
}
& $NativePython -m pip install -r (Join-Path $NativeRepository "requirements-native.txt")
if ($LASTEXITCODE -ne 0) { throw "Pinned native dependencies could not be installed" }
& $NativePython -m pip install --no-deps -e $NativeRepository
if ($LASTEXITCODE -ne 0) { throw "Native dependencies could not be installed" }
& $NativePython -B -m lab native --root $NativeRepository bootstrap @BootstrapArguments
if ($LASTEXITCODE -ne 0) { throw "Native bootstrap did not complete" }
