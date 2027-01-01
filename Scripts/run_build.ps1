# Runs one of the Breakout build scripts inside the Unreal Editor (headless), then quits.
#
#   .\Scripts\run_build.ps1 build_gameplay          # Blueprints, input, materials
#   .\Scripts\run_build.ps1 build_breakout          # the L_Breakout level
#   .\Scripts\run_build.ps1 build_gameplay -Phase assets
#
# Close the editor first: the scripts delete and recreate assets under /Game/Breakout.
# check_pc.ps1 looks first whether the PC is ready (nothing open, enough memory); -Anyway starts without asking it.
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [string]$Phase = "all",
    [int]$TimeoutSec = 1200,
    [switch]$WithRHI,
    [switch]$Offscreen,          # with -WithRHI: draw without opening any window
    [switch]$NoUnattended,
    [switch]$Anyway,
    [string]$Engine = ""         # empty: find_engine.ps1 looks for it
)

$ErrorActionPreference = "Stop"
$scripts = $PSScriptRoot
$projDir = Split-Path $scripts -Parent
$proj = Join-Path $projDir "SecretOfGrifinik.uproject"
if (-not $Engine) { $Engine = & (Join-Path $scripts "find_engine.ps1") }
$ue = Join-Path $Engine "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
if (-not $Script.EndsWith(".py")) { $Script += ".py" }
$target = Join-Path $scripts $Script
if (-not (Test-Path $target)) { throw "No such script: $target" }
if (-not $Anyway) { & (Join-Path $scripts "check_pc.ps1") -ReadOnly:($Script -match "^(test_|preview_)") }

$saved = Join-Path $projDir "Saved"
New-Item -ItemType Directory -Force $saved | Out-Null
$name = [IO.Path]::GetFileNameWithoutExtension($Script)
# The wrapper lives in a temp folder without spaces so it can be started with -ExecCmds="py <file>".
# (-ExecutePythonScript makes the editor quit right after the first frames, which breaks the play test.)
$wrapDir = Join-Path $env:TEMP "grifinik_build"
New-Item -ItemType Directory -Force $wrapDir | Out-Null
$wrapper = Join-Path $wrapDir "${name}_wrap.py"
$log = Join-Path $saved "${name}_log.txt"
$targetFwd = $target -replace '\\', '/'

@"
import os, traceback, unreal
os.environ['BREAKOUT_PHASE'] = '$Phase'
_g = {'__name__': '__main__', '__file__': r'$targetFwd'}
try:
    _p = r'$targetFwd'
    exec(compile(open(_p, encoding='utf-8').read(), _p, 'exec'), _g)
except Exception:
    unreal.log_error('WRAPPER EXCEPTION:\n' + traceback.format_exc())
    _g['KEEP_EDITOR_OPEN'] = False
finally:
    # scripts that keep running on editor ticks (e.g. the play test) quit the editor themselves
    if not _g.get('KEEP_EDITOR_OPEN'):
        unreal.SystemLibrary.quit_editor()
"@ | Set-Content -Encoding utf8 $wrapper

$wrapFwd = $wrapper -replace '\\', '/'
if ($wrapFwd -match ' ') { throw "Temp path has spaces: $wrapFwd" }
$argList = @($proj, "-ExecCmds=py $wrapFwd", "-nopause", "-nosplash", "-NoSound", "-stdout", "-FullStdOutLogOutput")
if (-not $NoUnattended) { $argList += "-unattended" }
if (-not $WithRHI) { $argList += "-nullrhi" }
if ($Offscreen) { $argList += "-RenderOffscreen" }
$quoted = $argList | ForEach-Object { if ($_ -match ' ') { if ($_ -like '-ExecCmds=*') { '-ExecCmds="' + $_.Substring(10) + '"' } else { '"' + $_ + '"' } } else { $_ } }

$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $ue -ArgumentList $quoted -RedirectStandardOutput $log -RedirectStandardError ($log + ".err") -PassThru -NoNewWindow
$null = $p.Handle      # (without this Windows PowerShell forgets the exit code: "exit=" stayed empty)
if (-not $p.WaitForExit($TimeoutSec * 1000)) { $p.Kill(); Write-Output "TIMEOUT - editor killed" }
Write-Output "exit=$($p.ExitCode) seconds=$([int]$sw.Elapsed.TotalSeconds) log=$log"
Select-String -Path $log -Pattern "WRAPPER EXCEPTION|Traceback|\[Breakout\].*(error|finished)|LogPython: Error|LogBlueprint: Error|LogScript: Warning|Assertion failed" |
    Select-Object -First 60 | ForEach-Object { $_.Line }
