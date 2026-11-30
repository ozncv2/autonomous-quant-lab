param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$BootstrapArguments
)

$ErrorActionPreference = "Stop"
$NativeRepository = Split-Path -Parent $PSScriptRoot
foreach ($NativeLaunchPath in @($NativeRepository, $env:PYTHONHOME, $env:PYTHONPATH, $env:PYTHONPYCACHEPREFIX)) {
    if ($NativeLaunchPath -match '(?i)(^|[\\/;])g[:|]|[\\/]g\$([\\/]|$)') {
        throw "Native setup refuses G: paths before launching Python"
    }
}
$NativeOriginalPath = $env:PATH
try {
    $NativePathEntries = foreach ($NativeRawEntry in ($NativeOriginalPath -split ';')) {
        $NativeEntry = $NativeRawEntry.Trim().Trim('"')
        if (-not $NativeEntry -or $NativeEntry -match '(?i)(^|[\\/])g[:|]|[\\/]g\$([\\/]|$)|%|(^|[\\/])\.\.([\\/]|$)') { continue }
        if ($NativeEntry -match '^([a-zA-Z]:[\\/]|\\\\[^\\/]+[\\/][^\\/]+)' -and $NativeEntry -notmatch '(?i)^\\\\[?.]\\(?![a-z]:\\|UNC\\)') {
            $NativeEntry
        }
    }
    $env:PATH = $NativePathEntries -join ';'
    $NativeLauncher = Get-Command py -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    $NativePythonArguments = @()
    if ($NativeLauncher) {
        $NativePythonArguments = @("-3")
    } else {
        $NativeLauncher = Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1
    }
    if ($NativeLauncher.Source -match '(?i)(^|[\\/])g[:|]|[\\/]g\$([\\/]|$)') {
        throw "The Python launcher must not be on G:"
    }
    $NativeVersionCheck = 'import sys; sys.exit(int(sys.version_info < (3, 13)))'
    & $NativeLauncher.Source @NativePythonArguments -E -S -B -c $NativeVersionCheck
    if ($LASTEXITCODE -ne 0 -and $NativePythonArguments.Count) {
        $NativePythonArguments = @("-3.13")
        & $NativeLauncher.Source @NativePythonArguments -E -S -B -c $NativeVersionCheck
    }
    if ($LASTEXITCODE -ne 0) { throw "Python 3.13 or newer is required" }
    & $NativeLauncher.Source @NativePythonArguments -E -S -B (Join-Path $NativeRepository "scripts\native_setup.py") --root $NativeRepository @BootstrapArguments
    if ($LASTEXITCODE -ne 0) { throw "Native bootstrap did not complete" }
} finally {
    $env:PATH = $NativeOriginalPath
}
