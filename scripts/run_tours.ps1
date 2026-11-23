# Start "python -m lab run --tours N" in a hidden console that no window or terminal can close.
# A process created through WMI is not a child of the calling shell, so it also survives when
# the terminal or the app that started it ends. Output is appended to <data_dir>/logs/run.log.
param([Parameter(Mandatory = $true)][ValidateRange(1, 1000)][int]$Tours)
$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "H:\github\algoritmic_hyblock\.venv\Scripts\python.exe" }
if (-not (Test-Path $python)) { throw "Python bulunamadi: $python" }
$logDir = if ($env:LAB_DATA_DIR) { Join-Path $env:LAB_DATA_DIR "logs" } else { "H:\algoritmic_hyblock_data\logs" }
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir "run.log"

$command = "cmd.exe /d /s /c `"`"$python`" -X utf8 -u -m lab run --tours $Tours >> `"$log`" 2>&1`""
$startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
$result = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine = $command; CurrentDirectory = $repo; ProcessStartupInformation = $startup
}
if ($result.ReturnValue -ne 0) { throw "Baslatilamadi (Win32_Process.Create: $($result.ReturnValue))" }
"Baslatildi: $Tours tur (pid $($result.ProcessId), gorunmez pencere)"
"Log: $log"
"Durdurmak icin: $(Join-Path $repo 'STOP') dosyasini olusturun."
