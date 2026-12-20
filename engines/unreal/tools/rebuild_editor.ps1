# Lead only. Close this project's Unreal Editor, build the editor target, relaunch it with the MCP server on,
# and wait until the MCP port answers. The unreal-mcp session dies with the editor: afterwards the Lead makes a
# first unreal-mcp call (list_toolsets); reconnecting MCP in the harness is needed only if that call fails.
#
# Install: copy to {{TOOLS_DIR}}/rebuild_editor.ps1 and fill the two defaults below in bootstrap step 5,
# or pass -UeRoot / -EditorTarget on every call.
# Run:     powershell -NoProfile -ExecutionPolicy Bypass -File {{TOOLS_DIR}}/rebuild_editor.ps1 -Uproject <path>.uproject
# Exit:    0 = built and the MCP port answers; 1 = editor would not close or did not come up; other = Build.bat's code.
param(
    [string]$UeRoot = '{{UE_ROOT}}',              # folder that contains Engine\ (e.g. C:\Program Files\Epic Games\UE_5.8)
    [string]$EditorTarget = '{{EDITOR_TARGET}}',  # e.g. MyGameEditor
    [string]$Uproject = '',                       # required: path of the .uproject (relative to the current folder or absolute)
    [int]$McpPort = 8000,                         # port of the ModelContextProtocol server (see .mcp.json)
    [int]$CloseTimeout = 180,                     # seconds to wait for a graceful close (unsaved-changes dialogs block it)
    [int]$StartTimeout = 420,                     # seconds to wait for the MCP port after launch (shader compiles are slow)
    [string]$QaDir = '',                          # optional: write the byte length of Saved\Logs\<Project>.log here as log_offset.txt
    [string]$ExtraArgs = '{{UE_EDITOR_EXTRA_ARGS}}' # optional: extra editor command-line arguments, e.g. '-CustomConfig=Null -nosteam' (network tests that need the Null online subsystem)
)
# No $ErrorActionPreference = 'Stop': Windows PowerShell 5.1 turns Build.bat's stderr lines (2>&1) into terminating errors.

if (-not $Uproject) { 'PASS -Uproject <path>.uproject'; exit 1 }
if (-not (Test-Path $Uproject)) { "MISSING $Uproject (check -Uproject)"; exit 1 }
$Uproject = (Resolve-Path $Uproject).Path
$Project = Split-Path $Uproject -Parent
$Engine = Join-Path $UeRoot 'Engine'
$Editor = Join-Path $Engine 'Binaries\Win64\UnrealEditor.exe'
$BuildBat = Join-Path $Engine 'Build\BatchFiles\Build.bat'
foreach ($p in @($Editor, $BuildBat)) { if (-not (Test-Path $p)) { "MISSING $p (check -UeRoot)"; exit 1 } }

# Only editors that have THIS project open; another project's editor is left alone. The launcher may pass the path with
# forward slashes or another letter case, so compare normalized.
$UprojectKey = $Uproject.Replace('/', '\').ToLowerInvariant()
function Get-ProjectEditor {
    @(Get-CimInstance Win32_Process -Filter "Name = 'UnrealEditor.exe'" |
        Where-Object { $_.CommandLine -and $_.CommandLine.Replace('/', '\').ToLowerInvariant().Contains($UprojectKey) } |
        ForEach-Object { Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue })
}

$open = Get-ProjectEditor
if ($open.Count -gt 0) {
    $open | ForEach-Object { $_.CloseMainWindow() | Out-Null }
    $open | Wait-Process -Timeout $CloseTimeout -ErrorAction SilentlyContinue
    if ((Get-ProjectEditor).Count -gt 0) { 'EDITOR STILL OPEN (save or dismiss its dialogs, then rerun)'; exit 1 }
}

# Build.bat prints thousands of lines; keep the errors and the final Result line.
& $BuildBat $EditorTarget Win64 Development "-Project=$Uproject" -WaitMutex 2>&1 |
    Select-String -Pattern ' error |Result:' | Select-Object -First 30 | ForEach-Object { $_.Line }
$code = $LASTEXITCODE
if ($code -ne 0) { "BUILD FAILED exit=$code"; exit $code }

# Headless commandlet and test runs can rewrite the per-project MCP settings without bAutoStartServer,
# so the server is forced on by the command line every time.
$editorArgs = "`"$Uproject`" -ModelContextProtocolStartServer"
if ($ExtraArgs) { $editorArgs += " $ExtraArgs" }
$proc = Start-Process -FilePath $Editor -ArgumentList $editorArgs -PassThru

# Ready = the MCP port accepts a TCP connection. Window titles are localized, so they are not used.
$deadline = (Get-Date).AddSeconds($StartTimeout)
$ready = $false
while ((Get-Date) -lt $deadline) {
    if ($proc.HasExited) { "EDITOR EXITED during start (exit=$($proc.ExitCode)); read $Project\Saved\Logs"; exit 1 }
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect('127.0.0.1', $McpPort); $ready = $true } catch { } finally { $client.Dispose() }
    if ($ready) { break }
    Start-Sleep -Seconds 2
}
if (-not $ready) { "MCP PORT $McpPort NOT OPEN after $StartTimeout s (editor pid $($proc.Id) still starting?)"; exit 1 }

if ($QaDir) {
    $log = Join-Path $Project ('Saved\Logs\' + [IO.Path]::GetFileNameWithoutExtension($Uproject) + '.log')
    New-Item -ItemType Directory -Force $QaDir | Out-Null
    $len = if (Test-Path $log) { (Get-Item $log).Length } else { 0 }
    $len | Out-File -Encoding ascii (Join-Path $QaDir 'log_offset.txt')
}
"EDITOR READY pid=$($proc.Id) mcp=127.0.0.1:$McpPort. Now make a first unreal-mcp call (list_toolsets) in the Lead session; reconnect MCP only if it fails."
exit 0
