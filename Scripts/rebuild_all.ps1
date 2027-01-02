# Builds the whole game from what is in Git: the C++ part, the art, both missions, the teaser and the main menu.
# Use it on a new PC, or whenever art or build scripts changed. Close the Unreal Editor first.
#
#   .\Scripts\rebuild_all.ps1                    # everything
#   .\Scripts\rebuild_all.ps1 -Tests             # everything, then the three play tests and pictures of every area
#   .\Scripts\rebuild_all.ps1 -From level1       # go on from a step (after an error was fixed)
#   .\Scripts\rebuild_all.ps1 -Only menu,test3   # just these steps
#   .\Scripts\rebuild_all.ps1 -List              # only show the steps
#
# It stops at the first step that does not end with "ERRORS (0)" (or "PASSED n / n") and says how to go on.
param(
    [string]$From = "",
    [string[]]$Only = @(),
    [switch]$Tests,
    [switch]$KeepGoing,          # do not stop at a step with errors
    [switch]$List,
    [string]$Engine = ""
)

$ErrorActionPreference = "Stop"
$scripts = $PSScriptRoot
$projDir = Split-Path $scripts -Parent
$proj = Join-Path $projDir "SecretOfGrifinik.uproject"

# The Blueprints and particles saved in Git stay: Unreal 5.9 cannot run the scripts that made them from nothing in 5.8
# (build_gameplay.py, the first two phases of build_offshore.py, build_fx.py); patch_blueprints.py updates them.
# id, script, phase, timeout in seconds (long: the first run from a hard disk is slow), needs the graphics card
# (every step that makes materials does: Unreal 5.9 does not compile them with -nullrhi)
$steps = @(
    @("compile",     "",                  "",       0,    $false),
    @("art",         "import_env",        "all",    14400, $true),
    @("mood",        "mood",              "materials", 3600, $true),
    @("people",      "import_characters", "all",    14400, $true),
    @("hands",       "import_hands",      "all",    3600,  $true),
    @("calm",        "make_calm_anims",   "all",    3600,  $false),
    @("story",       "make_story_anims",  "all",    3600,  $false),
    @("dissolve",    "make_dissolve",     "all",    3600,  $true),
    @("blueprints",  "patch_blueprints",  "all",    14400, $false),
    @("rain",        "build_offshore",    "rain",   14400, $true),
    @("level1",      "build_breakout",    "all",    14400, $true),
    @("level2",      "build_offshore",    "level",  14400, $false),
    @("teaser",      "build_offshore",    "teaser", 14400, $false),
    @("menu",        "build_menu",        "all",    14400, $true),
    @("test1",       "test_breakout",     "all",    7200, $false),
    @("test2",       "test_offshore",     "all",    7200, $true),
    @("test3",       "test_menu",         "all",    7200, $true),
    @("pictures",    "preview_levels",    "all",    14400, $true)
)
$ids = $steps | ForEach-Object { $_[0] }
$Only = @($Only | ForEach-Object { $_ -split "," } | Where-Object { $_ })   # "powershell -File" passes a,b as one word
foreach ($id in (@($From) + $Only)) {
    if ($id -and ($ids -notcontains $id)) { throw "No step '$id'. The steps are: $($ids -join ', ')" }
}
$go = $steps
if ($Only.Count) { $go = @($steps | Where-Object { $Only -contains $_[0] }) }
else {
    if ($From) { $go = @($steps | Select-Object -Skip ([array]::IndexOf($ids, $From))) }
    if (-not $Tests -and $From -notlike "test*" -and $From -ne "pictures") {
        $go = @($go | Where-Object { $_[0] -notlike "test*" -and $_[0] -ne "pictures" })
    }
}
if ($List) { $go | ForEach-Object { "{0,-12} {1} {2}" -f $_[0], $_[1], $_[2] }; return }

# ---- is everything there?
if (-not $Engine) { $Engine = & (Join-Path $scripts "find_engine.ps1") }
if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) {
    throw "The Unreal Editor is open. Save your work, close it, and start this again."
}
$lfs = @("ArtSource\Env\Props\SM_Env_Crane.fbx", "Content\Breakout\Maps\L_Breakout.umap")
foreach ($f in $lfs) {
    $p = Join-Path $projDir $f
    if (-not (Test-Path $p)) { throw "Missing: $f. Is the project downloaded completely?" }
    if ((Get-Item $p).Length -lt 1000) { throw "$f is only a placeholder. Run 'git lfs pull' in the project folder first." }
}

# ---- go
$total = [Diagnostics.Stopwatch]::StartNew()
$bad = @()
$i = 0
foreach ($s in $go) {
    $i++
    $id, $script, $phase, $timeout, $gpu = $s
    $sw = [Diagnostics.Stopwatch]::StartNew()
    Write-Host ""
    Write-Host "[$i/$($go.Count)] $id  $script $phase" -ForegroundColor Cyan
    if ($id -eq "compile") {
        $bat = Join-Path $Engine "Engine\Build\BatchFiles\Build.bat"
        & $bat SecretOfGrifinikEditor Win64 Development "-Project=$proj" -WaitMutex | Out-Host
        $ok = $LASTEXITCODE -eq 0
        $why = "the C++ part did not compile (see the lines above; is Visual Studio 2022 with 'Game development with C++' installed?)"
    }
    else {
        $report = Join-Path $projDir "Saved\${script}_report.txt"
        if (Test-Path $report) { Remove-Item $report }     # so that an old report is never taken for a new one
        $opt = @{ Script = $script; Phase = $phase; TimeoutSec = $timeout; Engine = $Engine }
        if ($gpu) { $opt.WithRHI = $true; $opt.Offscreen = $true }
        & (Join-Path $scripts "run_build.ps1") @opt | Out-Host
        $text = ""
        if (Test-Path $report) { $text = Get-Content $report -Raw }
        if ($text -match "PASSED (\d+) / (\d+)") {
            $ok = $Matches[1] -eq $Matches[2]
            $why = "$($Matches[0]), see $report"
        }
        else {
            $ok = $text -match "ERRORS \(0\)"
            $why = "it has errors, see $report"
            if (-not $text) { $why = "it did not finish, see Saved\${script}_log.txt" }
        }
    }
    $min = [math]::Round($sw.Elapsed.TotalMinutes, 1)
    if ($ok) { Write-Host "    fine ($min min)" -ForegroundColor Green; continue }
    Write-Host "    NOT FINE ($min min): $why" -ForegroundColor Red
    $bad += $id
    if (-not $KeepGoing) {
        Write-Host "Stopped. When it is fixed: .\Scripts\rebuild_all.ps1 -From $id" -ForegroundColor Yellow
        exit 1
    }
}
Write-Host ""
$min = [math]::Round($total.Elapsed.TotalMinutes)
if ($bad.Count) { Write-Host "Done in $min min, but look at: $($bad -join ', ')" -ForegroundColor Yellow; exit 1 }
Write-Host "Everything is built ($min min). Open SecretOfGrifinik.uproject and press Play." -ForegroundColor Green
