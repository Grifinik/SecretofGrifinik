# Is this PC ready for Unreal to work on the project? run_build.ps1 asks this before every step.
#
#   .\Scripts\check_pc.ps1              before a script that changes the project
#   .\Scripts\check_pc.ps1 -Build       before compiling the C++ code (that needs more memory)
#   .\Scripts\check_pc.ps1 -ReadOnly    before a test or pictures: an open game is then only worth a warning
#
# Why: builds and imports stopped again and again because the game or the editor was still open, or because the browser
# had taken the memory (1 January 2027: several times in one day). And about five hours of work were lost with the old
# notebook, because nobody had uploaded them. It says STOP for what will fail, and "note" for what may go wrong later.
param([switch]$Build, [switch]$ReadOnly)

$ErrorActionPreference = "Continue"      # (run_build.ps1 has "Stop": then a mere remark of git would end this)
$projDir = Split-Path $PSScriptRoot -Parent
$stop = @()
$notes = @()

# ---- the game or the editor is open: then no file can be saved and no code can be exchanged
foreach ($p in @(Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%' OR Name LIKE 'SecretOfGrifinik%'" -ErrorAction SilentlyContinue)) {
    $what = "Unreal is open"
    if ($p.Name -like "UnrealEditor-Cmd*") { $what = "another step is still running in Unreal without a window" }
    elseif ($p.CommandLine -match " -game") { $what = "the game is open" }
    $line = "$what ($($p.Name), number $($p.ProcessId)). Wait, or ask for it to be closed: what is not saved there would be lost."
    if ($ReadOnly) { $notes += $line } else { $stop += $line }
}

# ---- memory
$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
if ($os) {
    $free = $os.FreePhysicalMemory / 1MB      # (it counts in KB, so this is GB)
    $need = 2.5
    if ($Build) { $need = 4.5 }
    if ($free -lt $need) {
        $big = Get-Process | Group-Object ProcessName | ForEach-Object {
            # (only what belongs to the work is named; what else is open on the PC is nobody's business)
            $known = $_.Name -match "^(chrome|msedge|firefox|opera|brave|claude|blender|python|java|MSBuild|cl|link|UnrealEditor.*|SecretOfGrifinik.*)$"
            New-Object PSObject -Property @{ Name = $(if ($known) { $_.Name } else { "another program" }); GB = ($_.Group | Measure-Object WorkingSet64 -Sum).Sum / 1GB }
        } | Sort-Object GB -Descending | Select-Object -First 3 | ForEach-Object { "{0} {1:N1} GB" -f $_.Name, $_.GB }
        $line = "only {0:N1} GB of memory are free, {1} GB are needed. The biggest: {2}." -f $free, $need, ($big -join ", ")
        if ($Build) { $stop += $line } else { $notes += $line }
    }
}

# ---- disk
$drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot($projDir).Substring(0, 1)) -ErrorAction SilentlyContinue
if ($drive -and $drive.Free -ne $null -and $drive.Free -lt 5GB) { $stop += "only {0:N1} GB are free on drive {1}." -f ($drive.Free / 1GB), $drive.Name }

# ---- models and levels that are only placeholders of Git LFS
$empty = @(Get-ChildItem (Join-Path $projDir "Content"), (Join-Path $projDir "ArtSource") -Recurse -File -Include *.uasset, *.umap, *.fbx, *.png -ErrorAction SilentlyContinue |
    Where-Object { $_.Length -lt 200 } | Where-Object { [IO.File]::ReadAllText($_.FullName).StartsWith("version https://git-lfs") })
if ($empty.Count) { $stop += "$($empty.Count) files are only placeholders, for example $($empty[0].Name). Run 'git lfs pull' in the project folder." }

# ---- work that exists only on this PC
if (Get-Command git -ErrorAction SilentlyContinue) {
    $only = @(git -C $projDir log --branches --not --remotes --format=%ct 2>$null)
    if ($only.Count) {
        $hours = ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() - [long]($only | Sort-Object | Select-Object -First 1)) / 3600
        if ($hours -gt 2) { $notes += "{0} commits exist only on this PC, the oldest for {1:N0} hours. Upload them to a claude/ branch (GitHub's main needs Alex's yes)." -f $only.Count, $hours }
    }
    # the checks before every commit (Scripts\check.py)
    $hooks = (git -C $projDir rev-parse --git-path hooks 2>$null)
    $hook = Join-Path $PSScriptRoot "git_hook.sh"
    if ($hooks -and (Test-Path $hook)) {
        if (-not [IO.Path]::IsPathRooted($hooks)) { $hooks = Join-Path $projDir $hooks }
        foreach ($n in "pre-commit", "pre-merge-commit") {
            $to = Join-Path $hooks $n
            if (-not (Test-Path $to) -or ((Get-Content $to -Raw) -match "check\.py")) { Copy-Item $hook $to -Force -ErrorAction SilentlyContinue }
        }
    }
}

foreach ($n in $notes) { Write-Output "note: $n" }
if ($stop.Count) { throw ("This PC is not ready.`n" + (($stop | ForEach-Object { "STOP: $_" }) -join "`n")) }
Write-Output "PC ready"
